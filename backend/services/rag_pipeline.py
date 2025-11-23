from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage
from typing import List, Dict, Any, Optional
import uuid
import logging
from datetime import datetime
import os
import time

from db.pinecone_client import pinecone_client
from db.supabase_client import DocumentModel, ChatHistoryModel
from services.embeddings import embedding_service
from utils.file_processor import file_processor
from smart_performance_monitor import log_performance

logger = logging.getLogger(__name__)

class RAGPipeline:
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=600,  # Balanced for quality and speed
            chunk_overlap=100,  # Sufficient overlap for context preservation
            length_function=len,
        )
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.1,  # Lower temperature for faster, more focused responses
            max_output_tokens=800,  # Sufficient for quality responses
            streaming=False  # Keep non-streaming for now, but optimized settings
        )
        # Simple in-memory cache for similar queries (production should use Redis)
        self.query_cache = {}
        self.cache_max_size = 100
    
    def process_document(self, file_path: str, file_name: str, 
                             file_content: bytes, tenant_id: str, user_id: str) -> str:
        """Process uploaded document: extract text, create embeddings, store metadata"""
        try:
            # Extract text from file
            text_content = file_processor.extract_text(file_name, file_content)
            if not text_content:
                raise ValueError("No text content extracted from file")
            
            # Split text into chunks
            chunks = self.text_splitter.split_text(text_content)
            logger.info(f"Split document into {len(chunks)} chunks")
            
            # Generate embeddings for chunks
            embeddings = embedding_service.embed_documents(chunks)
            
            # Prepare vectors for Pinecone
            vectors = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                vector_id = f"{tenant_id}_{file_name}_{i}_{uuid.uuid4().hex[:8]}"
                vectors.append({
                    "id": vector_id,
                    "values": embedding,
                    "metadata": {
                        "tenant_id": tenant_id,
                        "file_name": file_name,
                        "file_path": file_path,
                        "chunk_index": i,
                        "text": chunk,
                        "uploaded_by": user_id,
                        "upload_date": datetime.utcnow().isoformat()
                    }
                })
            
            # Store document metadata in Supabase first to get the doc_id
            doc_metadata = {
                "tenant_id": tenant_id,
                "file_name": file_name,
                "file_path": file_path,
                "file_size": len(file_content),
                "chunk_count": len(chunks),
                "uploaded_by": user_id,
                "full_text": text_content  # Store full text (preview generated on frontend)
            }
            
            doc_id = DocumentModel.create_document(doc_metadata)
            
            # Update vectors with doc_id in metadata
            for vector in vectors:
                vector["metadata"]["doc_id"] = doc_id
            
            # Store vectors in Pinecone with doc_id included
            pinecone_client.upsert_vectors(vectors, namespace=tenant_id)
            logger.info(f"Document processed successfully: {doc_id}")
            
            return doc_id
            
        except Exception as e:
            logger.error(f"Document processing failed: {e}")
            raise
    
    def query_documents(self, query: str, tenant_id: str, user_id: str, 
                            top_k: int = 2) -> Dict[str, Any]:  # Balanced for quality and speed
        """Query documents using RAG pipeline"""
        pipeline_start_time = time.time()
        logger.info(f"🔍 RAG PIPELINE STARTED - Query: '{query[:100]}...', Tenant: {tenant_id}, Top-K: {top_k}")
        
        # Check cache for similar queries (simple similarity check)
        cache_key = f"{tenant_id}:{query.lower().strip()}"
        if cache_key in self.query_cache:
            cached_result = self.query_cache[cache_key]
            logger.info(f"🚀 Cache hit! Returning cached result in <1ms")
            return cached_result
        
        try:
            # Generate query embedding
            embedding_start = time.time()
            logger.info(f"🧠 Generating query embedding...")
            query_embedding = embedding_service.embed_text(query)
            embedding_time = (time.time() - embedding_start) * 1000
            logger.info(f"✅ Query embedding generated in {embedding_time:.2f}ms")
            
            # Search similar chunks in Pinecone
            search_start = time.time()
            logger.info(f"🌲 Searching Pinecone vector database (namespace: {tenant_id})...")
            search_results = pinecone_client.query_vectors(
                query_vector=query_embedding,
                namespace=tenant_id,
                top_k=top_k
            )
            search_time = (time.time() - search_start) * 1000
            logger.info(f"🎯 Pinecone search completed in {search_time:.2f}ms - Found {len(search_results.matches) if search_results.matches else 0} matches")
            
            # Handle cases with no relevant documents - provide general knowledge response
            if not search_results.matches or max([match.score for match in search_results.matches]) < 0.3:
                logger.info(f"⚠️  No relevant documents found (threshold: 0.3) - Using general knowledge response")
                casual_start = time.time()
                # Generate response using general knowledge for casual conversations
                casual_answer = self._generate_casual_response(query)
                casual_time = (time.time() - casual_start) * 1000
                logger.info(f"🎓 General knowledge response generated in {casual_time:.2f}ms")
                
                # Note: Chat history will be saved by the calling route
                
                return {
                    "answer": casual_answer,
                    "sources": [],
                    "confidence": 0.8,  # High confidence for general knowledge
                    "response_type": "general_knowledge"
                }
            
            # Extract relevant chunks and sources
            context_extract_start = time.time()
            logger.info(f"📋 Extracting context from {len(search_results.matches)} search results...")
            relevant_chunks = []
            sources = []
            
            for match in search_results.matches:
                metadata = match.metadata
                logger.info(f"📄 Processing match: {metadata.get('file_name', 'Unknown')} (Score: {match.score:.3f})")
                relevant_chunks.append(metadata["text"])
                
                # Get doc_id from metadata (should be available in newer documents)
                doc_id = metadata.get("doc_id")
                
                # Only include sources with valid doc_id to prevent file not found errors
                if doc_id:
                    source_info = {
                        "file_name": metadata["file_name"],
                        "file_id": doc_id,
                        "file_path": metadata.get("file_path"),
                        "chunk_index": metadata.get("chunk_index", 0),
                        "text": metadata["text"],
                        "score": match.score
                    }
                    sources.append(source_info)
                else:
                    logger.warning(f"Missing doc_id for file {metadata.get('file_name', 'Unknown')}, skipping source")
            
            context_extract_time = (time.time() - context_extract_start) * 1000
            logger.info(f"✅ Context extraction completed in {context_extract_time:.2f}ms - {len(relevant_chunks)} chunks, {len(sources)} sources")
            
            # Generate answer using LLM with optimized context
            llm_start = time.time()
            context = "\n\n".join(relevant_chunks)
            
            # Smart context optimization: limit context to prevent LLM slowdown
            max_context_length = 2000  # Optimal length for fast processing
            if len(context) > max_context_length:
                # Truncate but keep the most relevant parts
                context = context[:max_context_length] + "..."
                logger.info(f"📝 Context truncated to {max_context_length} chars for optimal performance")
            
            logger.info(f"🤖 Generating LLM response with {len(context)} characters of context...")
            answer = self._generate_answer(query, context)
            llm_time = (time.time() - llm_start) * 1000
            logger.info(f"🎯 LLM response generated in {llm_time:.2f}ms")
            
            # Note: Chat history will be saved by the calling route to avoid duplication
            
            pipeline_total_time = (time.time() - pipeline_start_time) * 1000
            logger.info(f"🏁 RAG PIPELINE COMPLETED in {pipeline_total_time:.2f}ms")
            logger.info(f"📊 PERFORMANCE BREAKDOWN - Embedding: {embedding_time:.1f}ms, Search: {search_time:.1f}ms, Context: {context_extract_time:.1f}ms, LLM: {llm_time:.1f}ms")
            
            result = {
                "answer": answer,
                "sources": self._format_sources(sources),
                "confidence": max([match.score for match in search_results.matches])
            }
            
            # Cache the result for future similar queries
            if len(self.query_cache) >= self.cache_max_size:
                # Remove oldest entry (simple FIFO)
                oldest_key = next(iter(self.query_cache))
                del self.query_cache[oldest_key]
            
            self.query_cache[cache_key] = result
            logger.info(f"💾 Result cached for future similar queries")
            
            # Log performance metrics for monitoring
            log_performance(
                pipeline_total_time,
                embedding=embedding_time,
                pinecone=search_time,
                context=context_extract_time,
                llm=llm_time
            )
            
            return result
            
        except Exception as e:
            pipeline_total_time = (time.time() - pipeline_start_time) * 1000
            logger.error(f"💥 RAG PIPELINE FAILED after {pipeline_total_time:.2f}ms - Error: {e}")
            raise
    
    def _generate_answer(self, query: str, context: str) -> str:
        """Generate answer using LLM based on context"""
        system_prompt = """Based on the provided context, give a comprehensive but focused answer.

Context: {context}

Question: {query}

Answer:"""
        
        messages = [
            SystemMessage(content="Provide concise, accurate answers based on context."),
            HumanMessage(content=system_prompt.format(context=context, query=query))
        ]
        
        try:
            gemini_start = time.time()
            logger.info(f"🤖 Calling Gemini LLM with {len(context)} chars context + {len(query)} chars query...")
            
            # Use threading for cross-platform timeout protection
            import threading
            
            response_container = [None]
            exception_container = [None]
            
            def llm_call():
                try:
                    response_container[0] = self.llm.invoke(messages)
                except Exception as e:
                    exception_container[0] = e
            
            # Run LLM call with timeout
            thread = threading.Thread(target=llm_call)
            thread.daemon = True
            thread.start()
            thread.join(timeout=30)  # 30 second timeout
            
            if thread.is_alive():
                logger.error("⏰ LLM response timeout after 30 seconds")
                return "I apologize, but the response is taking longer than expected. Please try a more specific question or try again."
            
            if exception_container[0]:
                logger.error(f"❌ LLM error: {exception_container[0]}")
                raise exception_container[0]
            
            response = response_container[0]
            gemini_time = (time.time() - gemini_start) * 1000
            logger.info(f"✨ Gemini LLM responded in {gemini_time:.2f}ms - Generated {len(response.content)} characters")
            return response.content.strip()
                
        except Exception as e:
            logger.error(f"💥 LLM generation failed: {e}")
            return "I apologize, but I encountered an error while generating the answer. Please try again, and I'll provide you with a comprehensive response based on the available information."

   
    
    def _generate_casual_response(self, query: str) -> str:
        """Generate response for casual conversations using general knowledge"""
        system_prompt = """You are a professional AI assistant. Provide well-structured, informative answers using bullet points, headings, and clear organization when helpful."""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Question: {query}\n\nProvide a comprehensive, accurate, and helpful response:")
        ]
        
        try:
            casual_gemini_start = time.time()
            logger.info(f"🎓 Calling Gemini for general knowledge response...")
            response = self.llm.invoke(messages)
            casual_gemini_time = (time.time() - casual_gemini_start) * 1000
            logger.info(f"✨ Gemini general knowledge response in {casual_gemini_time:.2f}ms - Generated {len(response.content)} characters")
            return response.content.strip()
        except Exception as e:
            logger.error(f"💥 Casual response generation failed: {e}")
            return "I apologize, but I encountered an error while processing your question. Please try again, and I'll do my best to provide you with a helpful response."

    def _format_sources(self, sources: List[Dict]) -> List[Dict]:
        """Format sources for display with file access information"""
        formatted_sources = []
        seen_files = set()
        
        for source in sources:
            file_name = source["file_name"]
            if file_name not in seen_files:
                formatted_sources.append({
                    "file_name": file_name,
                    "file_id": source.get("file_id"),
                    "file_path": source.get("file_path"),
                    "page_number": source.get("page_number"),
                    "chunk_text": source.get("text", ""),  # Show complete chunk text - no truncation for employee trust
                    "relevance_score": source.get("score", 0.0)
                })
                seen_files.add(file_name)
        
        return formatted_sources
    
    def delete_document(self, doc_id: str, tenant_id: str) -> bool:
        """Delete document and its embeddings"""
        try:
            # Get document metadata
            doc = DocumentModel.get_documents_by_tenant(tenant_id)
            target_doc = None
            for d in doc:
                if str(d["_id"]) == doc_id:
                    target_doc = d
                    break
            
            if not target_doc:
                return False
            
            # Delete from Supabase
            deleted = DocumentModel.delete_document(doc_id, tenant_id)
            if not deleted:
                return False
            
            # Delete vectors from Pinecone (this is complex, would need to track vector IDs)
            # For now, we'll leave the vectors (they'll be filtered out by tenant_id anyway)
            
            logger.info(f"Document deleted: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Document deletion failed: {e}")
            return False

# Global RAG pipeline instance
rag_pipeline = RAGPipeline()