from supabase import create_client, Client
import os
from datetime import datetime
import logging
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

class SupabaseDB:
    client: Client = None

supabase_db = SupabaseDB()

def init_db():
    """Initialize Supabase connection"""
    try:
        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_KEY")
        
        if not supabase_url or not supabase_key:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        
        supabase_db.client = create_client(supabase_url, supabase_key)
        
        # Test connection
        supabase_db.client.table('tenants').select("count", count='exact').limit(0).execute()
        logger.info("Supabase initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize Supabase: {e}")
        raise

def get_client() -> Client:
    """Get Supabase client instance"""
    if not supabase_db.client:
        init_db()
    return supabase_db.client

# User Model
class UserModel:
    @staticmethod
    def create_user(user_data: dict) -> str:
        """Create a new user"""
        client = get_client()
        response = client.table('users').insert(user_data).execute()
        return str(response.data[0]['id'])
    
    @staticmethod
    def get_user_by_email(email: str) -> Optional[dict]:
        """Get user by email"""
        client = get_client()
        response = client.table('users').select('*').eq('email', email).execute()
        return response.data[0] if response.data else None
    
    @staticmethod
    def get_user_by_id(user_id: str) -> Optional[dict]:
        """Get user by ID"""
        client = get_client()
        response = client.table('users').select('*').eq('id', user_id).execute()
        return response.data[0] if response.data else None
    
    @staticmethod
    def get_users_by_tenant(tenant_id: str) -> List[dict]:
        """Get all users for a tenant"""
        client = get_client()
        response = client.table('users').select('*').eq('tenant_id', tenant_id).execute()
        return response.data

# Tenant Model
class TenantModel:
    @staticmethod
    def create_tenant(tenant_data: dict) -> str:
        """Create a new tenant"""
        client = get_client()
        response = client.table('tenants').insert(tenant_data).execute()
        return str(response.data[0]['id'])
    
    @staticmethod
    def get_tenant_by_id(tenant_id: str) -> Optional[dict]:
        """Get tenant by ID"""
        client = get_client()
        response = client.table('tenants').select('*').eq('id', tenant_id).execute()
        return response.data[0] if response.data else None
    
    @staticmethod
    def get_tenant_by_name(name: str) -> Optional[dict]:
        """Get tenant by name"""
        client = get_client()
        response = client.table('tenants').select('*').eq('name', name).execute()
        return response.data[0] if response.data else None

# Document Model
class DocumentModel:
    @staticmethod
    def create_document(doc_data: dict) -> str:
        """Create a new document"""
        client = get_client()
        response = client.table('documents').insert(doc_data).execute()
        return str(response.data[0]['id'])
    
    @staticmethod
    def get_documents_by_tenant(tenant_id: str) -> List[dict]:
        """Get all documents for a tenant"""
        client = get_client()
        response = client.table('documents').select('*').eq('tenant_id', tenant_id).order('created_at', desc=True).execute()
        return response.data
    
    @staticmethod
    def get_document_by_id(doc_id: str, tenant_id: str) -> Optional[dict]:
        """Get document by ID and tenant"""
        client = get_client()
        response = client.table('documents').select('*').eq('id', doc_id).eq('tenant_id', tenant_id).execute()
        return response.data[0] if response.data else None
    
    @staticmethod
    def delete_document(doc_id: str, tenant_id: str) -> bool:
        """Delete a document"""
        client = get_client()
        response = client.table('documents').delete().eq('id', doc_id).eq('tenant_id', tenant_id).execute()
        return len(response.data) > 0

# Chat History Model
class ChatHistoryModel:
    @staticmethod
    def save_chat(chat_data: dict) -> str:
        """Save a chat message"""
        client = get_client()
        response = client.table('chat_history').insert(chat_data).execute()
        return str(response.data[0]['id'])
    
    @staticmethod
    def get_chat_history(tenant_id: str, user_id: str, limit: int = 50, session_id: str = None) -> List[dict]:
        """Get chat history for a user"""
        client = get_client()
        query = client.table('chat_history').select('*').eq('tenant_id', tenant_id).eq('user_id', user_id)
        
        if session_id:
            query = query.eq('session_id', session_id)
        
        response = query.order('created_at', desc=True).limit(limit).execute()
        return response.data
    
    @staticmethod
    def get_chat_sessions(tenant_id: str, user_id: str) -> List[dict]:
        """Get chat sessions for a user"""
        client = get_client()
        
        # Get all chats and group by session_id in Python (Supabase doesn't support complex aggregations easily)
        response = client.table('chat_history').select('session_id, query, created_at').eq('tenant_id', tenant_id).eq('user_id', user_id).order('created_at', desc=True).execute()
        
        # Group by session_id
        sessions_dict = {}
        for chat in response.data:
            session_id = chat['session_id']
            if session_id not in sessions_dict:
                sessions_dict[session_id] = {
                    'session_id': session_id,
                    'last_message': chat['created_at'],
                    'message_count': 1,
                    'first_query': chat['query']
                }
            else:
                sessions_dict[session_id]['message_count'] += 1
        
        # Format and limit to 20 sessions
        sessions = []
        for session in list(sessions_dict.values())[:20]:
            preview = session['first_query'][:50] + "..." if len(session['first_query']) > 50 else session['first_query']
            sessions.append({
                'session_id': session['session_id'],
                'last_message': session['last_message'],
                'message_count': session['message_count'],
                'preview': preview
            })
        
        return sessions
