#!/usr/bin/env python3
"""
Quick test to check available Gemini models
"""
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from dotenv import load_dotenv
load_dotenv()

import google.generativeai as genai

def list_available_models():
    """List all available Gemini models"""
    try:
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            print("❌ No GOOGLE_API_KEY found")
            return
            
        genai.configure(api_key=api_key)
        
        print("📋 Available Gemini Models:")
        print("-" * 40)
        
        for model in genai.list_models():
            print(f"📦 {model.name}")
            if hasattr(model, 'supported_generation_methods'):
                methods = model.supported_generation_methods
                print(f"   Methods: {', '.join(methods)}")
            print()
            
    except Exception as e:
        print(f"❌ Error listing models: {e}")

if __name__ == "__main__":
    list_available_models()