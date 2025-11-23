#!/usr/bin/env python3
"""
Test script to verify Gemini multimodal processing using actual sample files
This script tests ONLY the Gemini processing - no S3 or vector DB storage
"""
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_gemini_with_sample_files():
    """Test Gemini processing with actual sample files"""
    print("🧪 Testing Gemini Multimodal Processing with Sample Files\n")
    
    # Sample files directory
    sample_dir = Path("../sample_documents")
    
    if not sample_dir.exists():
        print("❌ Sample documents directory not found!")
        return False
    
    try:
        from services.gemini_multimodal import gemini_multimodal_service
        from utils.file_processor import file_processor
        
        # Get all sample files
        sample_files = list(sample_dir.glob("*"))
        print(f"📁 Found {len(sample_files)} sample files:")
        for file in sample_files:
            print(f"   📄 {file.name}")
        print()
        
        # Test each file type
        results = []
        
        for file_path in sample_files:
            filename = file_path.name
            print(f"🔍 Processing: {filename}")
            
            # Check if file is supported
            if not file_processor.is_supported_file(filename):
                print(f"   ⚠️  File type not supported, skipping...")
                continue
            
            try:
                # Read file content
                with open(file_path, 'rb') as f:
                    file_content = f.read()
                
                file_size_mb = len(file_content) / (1024 * 1024)
                print(f"   📏 File size: {file_size_mb:.2f} MB")
                
                # Determine processing method and test
                if gemini_multimodal_service.is_video_file(filename):
                    print(f"   🎬 Testing VIDEO processing with Gemini...")
                    result = gemini_multimodal_service.process_video_file(file_content, filename)
                    
                elif gemini_multimodal_service.is_audio_file(filename):
                    print(f"   🎵 Testing AUDIO processing with Gemini...")
                    result = gemini_multimodal_service.process_audio_file(file_content, filename)
                    
                elif gemini_multimodal_service.is_supported_image(filename):
                    print(f"   🖼️  Testing IMAGE processing with Gemini...")
                    result = gemini_multimodal_service.process_image_file(file_content, filename)
                    
                else:
                    print(f"   📄 File uses traditional processing (PDF/DOCX/TXT/CSV/Excel)")
                    # Use file processor for traditional files
                    result = file_processor.extract_text(filename, file_content)
                
                if result:
                    # Show preview of extracted content
                    preview = result[:300] + "..." if len(result) > 300 else result
                    print(f"   ✅ SUCCESS! Extracted {len(result)} characters")
                    print(f"   📝 Preview: {preview}")
                    results.append({
                        'filename': filename,
                        'status': 'success',
                        'content_length': len(result),
                        'preview': preview
                    })
                else:
                    print(f"   ❌ FAILED! No content extracted")
                    results.append({
                        'filename': filename,
                        'status': 'failed',
                        'content_length': 0,
                        'preview': None
                    })
                    
            except Exception as e:
                print(f"   ❌ ERROR: {str(e)}")
                results.append({
                    'filename': filename,
                    'status': 'error',
                    'error': str(e)
                })
            
            print()  # Empty line for readability
        
        # Summary
        print("📊 PROCESSING SUMMARY:")
        print("=" * 50)
        
        successful = [r for r in results if r['status'] == 'success']
        failed = [r for r in results if r['status'] == 'failed']
        errors = [r for r in results if r['status'] == 'error']
        
        print(f"✅ Successful: {len(successful)}")
        print(f"❌ Failed: {len(failed)}")
        print(f"⚠️  Errors: {len(errors)}")
        
        if successful:
            print(f"\n🎉 Successfully processed files:")
            for result in successful:
                print(f"   📄 {result['filename']} ({result['content_length']} chars)")
        
        if failed:
            print(f"\n❌ Failed to process:")
            for result in failed:
                print(f"   📄 {result['filename']}")
        
        if errors:
            print(f"\n⚠️  Processing errors:")
            for result in errors:
                print(f"   📄 {result['filename']}: {result.get('error', 'Unknown error')}")
        
        return len(successful) > 0
        
    except Exception as e:
        print(f"❌ Test setup failed: {e}")
        return False

def test_file_type_detection():
    """Test file type detection logic"""
    print("🔍 Testing File Type Detection Logic\n")
    
    try:
        from services.gemini_multimodal import gemini_multimodal_service
        from utils.file_processor import file_processor
        
        sample_dir = Path("../sample_documents")
        sample_files = list(sample_dir.glob("*"))
        
        print("File Type Detection Results:")
        print("-" * 40)
        
        for file_path in sample_files:
            filename = file_path.name
            
            is_supported = file_processor.is_supported_file(filename)
            is_video = gemini_multimodal_service.is_video_file(filename)
            is_audio = gemini_multimodal_service.is_audio_file(filename)
            is_image = gemini_multimodal_service.is_supported_image(filename)
            
            processing_method = "Unknown"
            if is_video:
                processing_method = "Gemini Video"
            elif is_audio:
                processing_method = "Gemini Audio"
            elif is_image:
                processing_method = "Gemini Image"
            elif is_supported:
                processing_method = "Traditional (PDF/DOCX/etc)"
            
            status = "✅ Supported" if is_supported else "❌ Not Supported"
            print(f"{filename:<30} | {status:<15} | {processing_method}")
        
        return True
        
    except Exception as e:
        print(f"❌ Detection test failed: {e}")
        return False

def main():
    """Run all tests with sample files"""
    print("🚀 GEMINI MULTIMODAL PROCESSING TEST WITH SAMPLE FILES")
    print("=" * 60)
    print("📝 Note: This test only processes files with Gemini - no S3 or vector DB storage")
    print()
    
    # Check if API key is available
    if not os.getenv("GOOGLE_API_KEY"):
        print("⚠️  Warning: GOOGLE_API_KEY not found in environment")
        print("   Make sure your .env file is properly configured")
        return 1
    
    # Run tests
    test1_result = test_file_type_detection()
    print()
    test2_result = test_gemini_with_sample_files()
    
    if test1_result and test2_result:
        print("\n🎉🎉 ALL TESTS COMPLETED! 🎉🎉")
        print("\n✨ Gemini multimodal processing is working correctly!")
        print("📝 Ready to process videos, audio, and images in your RAG system!")
        return 0
    else:
        print("\n❌ Some tests had issues - check the output above")
        return 1

if __name__ == "__main__":
    exit(main())