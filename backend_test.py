#!/usr/bin/env python3
"""
Backend API Testing for Noorvion Fitness App
Tests all critical backend endpoints systematically
"""

import requests
import json
import base64
import uuid
from datetime import datetime
import sys
import os

# Backend URL from environment
BACKEND_URL = "https://noorvion-fitness.preview.emergentagent.com/api"

class NoorvionBackendTester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.test_user_id = None
        self.test_results = {
            "passed": 0,
            "failed": 0,
            "errors": []
        }
        
    def log_result(self, test_name, success, message=""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        
        if success:
            self.test_results["passed"] += 1
        else:
            self.test_results["failed"] += 1
            self.test_results["errors"].append(f"{test_name}: {message}")
    
    def create_test_image_base64(self):
        """Create a simple test image as base64"""
        # Create a simple 100x100 white image with text
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        try:
            # Create white image
            img = Image.new('RGB', (100, 100), color='white')
            draw = ImageDraw.Draw(img)
            
            # Add text
            draw.text((10, 40), "FOOD", fill='black')
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='JPEG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode()
            return img_base64
        except ImportError:
            # Fallback: create a minimal base64 image
            # This is a 1x1 white pixel JPEG
            return "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/2wBDAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwA/8A"

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        try:
            response = requests.get(f"{self.base_url}/")
            if response.status_code == 200:
                data = response.json()
                if "Noorvion Fitness API" in data.get("message", ""):
                    self.log_result("Root Endpoint", True, "API is accessible")
                    return True
                else:
                    self.log_result("Root Endpoint", False, f"Unexpected message: {data}")
                    return False
            else:
                self.log_result("Root Endpoint", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Root Endpoint", False, f"Connection error: {str(e)}")
            return False

    def test_user_registration(self):
        """Test user registration endpoint"""
        try:
            # Test data with realistic values
            test_user = {
                "email": "sarah.johnson@noorvion.com",
                "password": "SecurePass123",
                "age": 28,
                "gender": "female",
                "height": 165.0,
                "weight": 62.0,
                "goal_weight": 58.0,
                "activity_level": "moderate",
                "goal": "lose"
            }
            
            response = requests.post(f"{self.base_url}/auth/register", json=test_user)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                required_fields = ["id", "email", "daily_calorie_target"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("User Registration", False, f"Missing fields: {missing_fields}")
                    return False
                
                # Check password is not returned
                if "password" in data:
                    self.log_result("User Registration", False, "Password returned in response (security issue)")
                    return False
                
                # Check daily calorie target is calculated
                if data["daily_calorie_target"] <= 0:
                    self.log_result("User Registration", False, "Invalid daily calorie target")
                    return False
                
                # Store user ID for subsequent tests
                self.test_user_id = data["id"]
                self.log_result("User Registration", True, f"User created with ID: {self.test_user_id}, Target: {data['daily_calorie_target']} cal")
                return True
            else:
                self.log_result("User Registration", False, f"Status: {response.status_code}, Response: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("User Registration", False, f"Error: {str(e)}")
            return False

    def test_duplicate_registration(self):
        """Test duplicate email registration (should fail)"""
        try:
            duplicate_user = {
                "email": "sarah.johnson@noorvion.com",  # Same email as above
                "password": "AnotherPass456",
                "age": 30,
                "gender": "female",
                "height": 170.0,
                "weight": 65.0,
                "activity_level": "active",
                "goal": "maintain"
            }
            
            response = requests.post(f"{self.base_url}/auth/register", json=duplicate_user)
            
            if response.status_code == 400:
                self.log_result("Duplicate Registration Prevention", True, "Correctly rejected duplicate email")
                return True
            else:
                self.log_result("Duplicate Registration Prevention", False, f"Should return 400, got: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("Duplicate Registration Prevention", False, f"Error: {str(e)}")
            return False

    def test_user_login(self):
        """Test user login endpoint"""
        try:
            login_data = {
                "email": "sarah.johnson@noorvion.com",
                "password": "SecurePass123"
            }
            
            response = requests.post(f"{self.base_url}/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                if "id" not in data or "email" not in data:
                    self.log_result("User Login", False, "Missing user data in response")
                    return False
                
                # Check password is not returned
                if "password" in data:
                    self.log_result("User Login", False, "Password returned in response (security issue)")
                    return False
                
                self.log_result("User Login", True, f"Login successful for user: {data['email']}")
                return True
            else:
                self.log_result("User Login", False, f"Status: {response.status_code}, Response: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("User Login", False, f"Error: {str(e)}")
            return False

    def test_invalid_login(self):
        """Test login with wrong credentials"""
        try:
            invalid_login = {
                "email": "sarah.johnson@noorvion.com",
                "password": "WrongPassword"
            }
            
            response = requests.post(f"{self.base_url}/auth/login", json=invalid_login)
            
            if response.status_code == 401:
                self.log_result("Invalid Login Prevention", True, "Correctly rejected invalid credentials")
                return True
            else:
                self.log_result("Invalid Login Prevention", False, f"Should return 401, got: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("Invalid Login Prevention", False, f"Error: {str(e)}")
            return False

    def test_food_image_analysis(self):
        """Test AI food image analysis - MOST CRITICAL TEST"""
        try:
            if not self.test_user_id:
                self.log_result("Food Image Analysis", False, "No test user ID available")
                return False
            
            # Create test image
            test_image = self.create_test_image_base64()
            
            analysis_request = {
                "image_base64": test_image,
                "user_id": self.test_user_id
            }
            
            print("   Sending image to AI for analysis...")
            response = requests.post(f"{self.base_url}/food/analyze", json=analysis_request, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                required_fields = ["food_name", "calories", "protein", "carbs", "fat", "portion_info"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Food Image Analysis", False, f"Missing fields: {missing_fields}")
                    return False
                
                # Check data types and reasonable values
                try:
                    calories = float(data["calories"])
                    protein = float(data["protein"])
                    carbs = float(data["carbs"])
                    fat = float(data["fat"])
                    
                    if calories < 0 or protein < 0 or carbs < 0 or fat < 0:
                        self.log_result("Food Image Analysis", False, "Negative nutritional values")
                        return False
                    
                    if calories > 10000:  # Unreasonably high
                        self.log_result("Food Image Analysis", False, f"Unreasonably high calories: {calories}")
                        return False
                    
                except (ValueError, TypeError):
                    self.log_result("Food Image Analysis", False, "Non-numeric nutritional values")
                    return False
                
                self.log_result("Food Image Analysis", True, 
                              f"AI Analysis: {data['food_name']}, {calories} cal, {protein}g protein")
                return True
            else:
                self.log_result("Food Image Analysis", False, 
                              f"Status: {response.status_code}, Response: {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            self.log_result("Food Image Analysis", False, "Request timeout (AI service may be slow)")
            return False
        except Exception as e:
            self.log_result("Food Image Analysis", False, f"Error: {str(e)}")
            return False

    def test_food_logging(self):
        """Test food entry logging"""
        try:
            if not self.test_user_id:
                self.log_result("Food Logging", False, "No test user ID available")
                return False
            
            # Test food entry
            food_entry = {
                "user_id": self.test_user_id,
                "food_name": "Grilled Chicken Breast",
                "calories": 165.0,
                "protein": 31.0,
                "carbs": 0.0,
                "fat": 3.6,
                "image_base64": self.create_test_image_base64(),
                "portion_info": "100g serving"
            }
            
            response = requests.post(f"{self.base_url}/food/log", json=food_entry)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                if "id" not in data or "date" not in data:
                    self.log_result("Food Logging", False, "Missing required fields in response")
                    return False
                
                # Check date format
                try:
                    datetime.strptime(data["date"], "%Y-%m-%d")
                except ValueError:
                    self.log_result("Food Logging", False, f"Invalid date format: {data['date']}")
                    return False
                
                self.log_result("Food Logging", True, f"Food logged: {data['food_name']} on {data['date']}")
                return True
            else:
                self.log_result("Food Logging", False, f"Status: {response.status_code}, Response: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Food Logging", False, f"Error: {str(e)}")
            return False

    def test_food_log_retrieval(self):
        """Test food log retrieval"""
        try:
            if not self.test_user_id:
                self.log_result("Food Log Retrieval", False, "No test user ID available")
                return False
            
            # Test without date filter
            response = requests.get(f"{self.base_url}/food/log/{self.test_user_id}")
            
            if response.status_code == 200:
                data = response.json()
                
                if not isinstance(data, list):
                    self.log_result("Food Log Retrieval", False, "Response should be a list")
                    return False
                
                # Test with date filter
                today = datetime.utcnow().strftime("%Y-%m-%d")
                response_filtered = requests.get(f"{self.base_url}/food/log/{self.test_user_id}?date={today}")
                
                if response_filtered.status_code == 200:
                    filtered_data = response_filtered.json()
                    self.log_result("Food Log Retrieval", True, 
                                  f"Retrieved {len(data)} total entries, {len(filtered_data)} for today")
                    return True
                else:
                    self.log_result("Food Log Retrieval", False, 
                                  f"Date filtering failed: {response_filtered.status_code}")
                    return False
            else:
                self.log_result("Food Log Retrieval", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("Food Log Retrieval", False, f"Error: {str(e)}")
            return False

    def test_daily_summary(self):
        """Test daily summary calculation"""
        try:
            if not self.test_user_id:
                self.log_result("Daily Summary", False, "No test user ID available")
                return False
            
            # Test without date (should use today)
            response = requests.get(f"{self.base_url}/food/summary/{self.test_user_id}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                required_fields = ["date", "total_calories", "total_protein", "total_carbs", 
                                 "total_fat", "daily_target", "remaining_calories", "entries_count"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Daily Summary", False, f"Missing fields: {missing_fields}")
                    return False
                
                # Check calculations
                expected_remaining = data["daily_target"] - data["total_calories"]
                if abs(data["remaining_calories"] - expected_remaining) > 0.01:
                    self.log_result("Daily Summary", False, "Incorrect remaining calories calculation")
                    return False
                
                # Test with specific date
                today = datetime.utcnow().strftime("%Y-%m-%d")
                response_dated = requests.get(f"{self.base_url}/food/summary/{self.test_user_id}?date={today}")
                
                if response_dated.status_code == 200:
                    self.log_result("Daily Summary", True, 
                                  f"Summary: {data['total_calories']}/{data['daily_target']} cal, "
                                  f"{data['entries_count']} entries")
                    return True
                else:
                    self.log_result("Daily Summary", False, f"Date parameter failed: {response_dated.status_code}")
                    return False
            else:
                self.log_result("Daily Summary", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("Daily Summary", False, f"Error: {str(e)}")
            return False

    def run_all_tests(self):
        """Run all backend tests in order"""
        print("🚀 Starting Noorvion Fitness Backend API Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 60)
        
        # Test in order of priority
        tests = [
            ("API Connectivity", self.test_root_endpoint),
            ("User Registration", self.test_user_registration),
            ("Duplicate Registration Prevention", self.test_duplicate_registration),
            ("User Login", self.test_user_login),
            ("Invalid Login Prevention", self.test_invalid_login),
            ("Food Image Analysis (CRITICAL)", self.test_food_image_analysis),
            ("Food Logging", self.test_food_logging),
            ("Food Log Retrieval", self.test_food_log_retrieval),
            ("Daily Summary", self.test_daily_summary),
        ]
        
        for test_name, test_func in tests:
            print(f"\n🧪 Testing: {test_name}")
            test_func()
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        print(f"📈 Success Rate: {(self.test_results['passed'] / (self.test_results['passed'] + self.test_results['failed']) * 100):.1f}%")
        
        if self.test_results['errors']:
            print("\n🚨 FAILED TESTS:")
            for error in self.test_results['errors']:
                print(f"   • {error}")
        
        return self.test_results['failed'] == 0

if __name__ == "__main__":
    tester = NoorvionBackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)