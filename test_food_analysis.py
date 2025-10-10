#!/usr/bin/env python3
"""
Quick test for food analysis endpoint
"""

import requests
import json
import base64

BACKEND_URL = "https://noorvion-fitness.preview.emergentagent.com/api"

def create_test_image_base64():
    """Create a simple test image as base64"""
    # This is a 1x1 white pixel JPEG
    return "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/2wBDAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwA/8A"

def test_food_analysis():
    """Test the food analysis endpoint"""
    test_image = create_test_image_base64()
    
    analysis_request = {
        "image_base64": test_image,
        "user_id": "test-user-123"
    }
    
    print("Testing food analysis endpoint...")
    try:
        response = requests.post(f"{BACKEND_URL}/food/analyze", json=analysis_request, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ SUCCESS: Food analysis working")
            print(f"Food: {data.get('food_name')}")
            print(f"Calories: {data.get('calories')}")
            print(f"Protein: {data.get('protein')}g")
            return True
        else:
            print("❌ FAILED: Food analysis not working")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

if __name__ == "__main__":
    test_food_analysis()