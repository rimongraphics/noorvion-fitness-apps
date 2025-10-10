from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ===== MODELS =====

class UserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    password: str  # In production, this should be hashed
    age: int
    gender: str  # "male" or "female"
    height: float  # in cm
    weight: float  # in kg
    goal_weight: Optional[float] = None  # in kg
    activity_level: str  # "sedentary", "light", "moderate", "active", "very_active"
    goal: str  # "lose", "maintain", "gain"
    daily_calorie_target: float
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserProfileCreate(BaseModel):
    email: str
    password: str
    age: int
    gender: str
    height: float
    weight: float
    goal_weight: Optional[float] = None
    activity_level: str
    goal: str


class UserLogin(BaseModel):
    email: str
    password: str


class FoodEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    food_name: str
    calories: float
    protein: float = 0
    carbs: float = 0
    fat: float = 0
    image_base64: Optional[str] = None
    portion_info: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    date: str  # YYYY-MM-DD format for easy querying


class FoodEntryCreate(BaseModel):
    user_id: str
    food_name: str
    calories: float
    protein: float = 0
    carbs: float = 0
    fat: float = 0
    image_base64: Optional[str] = None
    portion_info: Optional[str] = None


class ImageAnalysisRequest(BaseModel):
    image_base64: str
    user_id: str


class ImageAnalysisResponse(BaseModel):
    food_name: str
    calories: float
    protein: float
    carbs: float
    fat: float
    portion_info: str


# ===== HELPER FUNCTIONS =====

def calculate_bmr(age: int, gender: str, weight: float, height: float) -> float:
    """Calculate Basal Metabolic Rate using Mifflin-St Jeor Equation"""
    if gender.lower() == "male":
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:  # female
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    return bmr


def calculate_tdee(bmr: float, activity_level: str) -> float:
    """Calculate Total Daily Energy Expenditure"""
    activity_multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
        "very_active": 1.9
    }
    return bmr * activity_multipliers.get(activity_level, 1.2)


def calculate_daily_calorie_target(age: int, gender: str, weight: float, height: float, 
                                   activity_level: str, goal: str, goal_weight: Optional[float] = None) -> float:
    """Calculate daily calorie target based on user profile"""
    bmr = calculate_bmr(age, gender, weight, height)
    tdee = calculate_tdee(bmr, activity_level)
    
    if goal == "lose":
        # Create a 500 calorie deficit for ~0.5kg per week loss
        return max(tdee - 500, 1200)  # Never go below 1200 calories
    elif goal == "gain":
        # Create a 500 calorie surplus for ~0.5kg per week gain
        return tdee + 500
    else:  # maintain
        return tdee


async def analyze_food_image(image_base64: str) -> dict:
    """Analyze food image using AI and return nutritional information"""
    try:
        # Get API key from environment
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise ValueError("EMERGENT_LLM_KEY not found in environment")
        
        # Create chat instance with proper configuration
        chat = LlmChat(
            api_key=api_key,
            session_id=str(uuid.uuid4()),
            system_message="You are a nutrition expert. Analyze food images and provide accurate calorie and macronutrient information."
        )
        
        # Configure to use GPT-4o
        chat.with_model("openai", "gpt-4o")
        
        # Create image content
        image_content = ImageContent(image_base64=image_base64)
        
        # Create message with image
        message = UserMessage(
            text="""You MUST analyze this food image and respond with ONLY valid JSON in this exact format:

{
    "food_name": "name of the food",
    "calories": 450,
    "protein": 25,
    "carbs": 50,
    "fat": 15,
    "portion_info": "1 bowl / 200g"
}

CRITICAL REQUIREMENTS:
- Return ONLY the JSON object, no other text
- If you cannot identify the food, still return JSON with "Unidentified Food" as food_name
- All numeric values must be numbers, not strings
- Do not include explanations, markdown, or any text outside the JSON

Even for unclear images, provide your best estimate in the required JSON format.""",
            file_contents=[image_content]
        )
        
        # Send message and get response
        response = await chat.send_message(message)
        logger.info(f"AI Response: {response}")
        
        # Parse the response
        import json
        # Clean the response - remove markdown code blocks if present
        response_text = str(response).strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        # Handle non-JSON responses from AI
        if not response_text or not response_text.startswith("{"):
            logger.warning(f"AI returned non-JSON response: {response_text}")
            # Return default values for unrecognizable images
            return {
                "food_name": "Unidentified Food Item",
                "calories": 200.0,
                "protein": 10.0,
                "carbs": 20.0,
                "fat": 8.0,
                "portion_info": "1 serving (estimated)"
            }
        
        try:
            result = json.loads(response_text)
        except json.JSONDecodeError as json_error:
            logger.warning(f"JSON parsing failed: {json_error}. Response: {response_text}")
            # Return default values for parsing errors
            return {
                "food_name": "Unidentified Food Item",
                "calories": 200.0,
                "protein": 10.0,
                "carbs": 20.0,
                "fat": 8.0,
                "portion_info": "1 serving (estimated)"
            }
        
        return {
            "food_name": result.get("food_name", "Unknown Food"),
            "calories": float(result.get("calories", 0)),
            "protein": float(result.get("protein", 0)),
            "carbs": float(result.get("carbs", 0)),
            "fat": float(result.get("fat", 0)),
            "portion_info": result.get("portion_info", "1 serving")
        }
        
    except Exception as e:
        logger.error(f"Error analyzing food image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to analyze image: {str(e)}")


# ===== ROUTES =====

@api_router.get("/")
async def root():
    return {"message": "Noorvion Fitness API - AI Calorie Tracker"}


# User Authentication & Profile Routes

@api_router.post("/auth/register")
async def register_user(profile_data: UserProfileCreate):
    """Register a new user and calculate their daily calorie target"""
    try:
        # Check if user already exists
        existing_user = await db.users.find_one({"email": profile_data.email})
        if existing_user:
            raise HTTPException(status_code=400, detail="User with this email already exists")
        
        # Calculate daily calorie target
        daily_target = calculate_daily_calorie_target(
            age=profile_data.age,
            gender=profile_data.gender,
            weight=profile_data.weight,
            height=profile_data.height,
            activity_level=profile_data.activity_level,
            goal=profile_data.goal,
            goal_weight=profile_data.goal_weight
        )
        
        # Create user profile
        user = UserProfile(
            **profile_data.dict(),
            daily_calorie_target=daily_target
        )
        
        await db.users.insert_one(user.dict())
        
        # Return user without password
        user_dict = user.dict()
        del user_dict['password']
        return user_dict
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registering user: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/auth/login")
async def login_user(login_data: UserLogin):
    """Login user and return profile"""
    try:
        user = await db.users.find_one({
            "email": login_data.email,
            "password": login_data.password
        })
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        # Remove password from response
        del user['_id']
        del user['password']
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error logging in: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/user/{user_id}")
async def get_user_profile(user_id: str):
    """Get user profile by ID"""
    try:
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        del user['_id']
        del user['password']
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user profile: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Food Analysis & Logging Routes

@api_router.post("/food/analyze", response_model=ImageAnalysisResponse)
async def analyze_food(request: ImageAnalysisRequest):
    """Analyze food image and return nutritional information"""
    try:
        result = await analyze_food_image(request.image_base64)
        return ImageAnalysisResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in analyze_food endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/food/log")
async def log_food_entry(entry: FoodEntryCreate):
    """Log a food entry for a user"""
    try:
        # Create food entry with current date
        food_entry = FoodEntry(
            **entry.dict(),
            date=datetime.utcnow().strftime("%Y-%m-%d")
        )
        
        await db.food_entries.insert_one(food_entry.dict())
        return food_entry
        
    except Exception as e:
        logger.error(f"Error logging food entry: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/food/log/{user_id}")
async def get_food_log(user_id: str, date: Optional[str] = None):
    """Get food log for a user. If date is provided, filter by that date (YYYY-MM-DD)"""
    try:
        query = {"user_id": user_id}
        if date:
            query["date"] = date
        
        entries = await db.food_entries.find(query).sort("timestamp", -1).to_list(1000)
        
        # Remove MongoDB _id
        for entry in entries:
            del entry['_id']
        
        return entries
        
    except Exception as e:
        logger.error(f"Error getting food log: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/food/summary/{user_id}")
async def get_daily_summary(user_id: str, date: Optional[str] = None):
    """Get daily summary of calories and macros for a user"""
    try:
        if not date:
            date = datetime.utcnow().strftime("%Y-%m-%d")
        
        # Get all entries for the date
        entries = await db.food_entries.find({
            "user_id": user_id,
            "date": date
        }).to_list(1000)
        
        # Calculate totals
        total_calories = sum(entry.get('calories', 0) for entry in entries)
        total_protein = sum(entry.get('protein', 0) for entry in entries)
        total_carbs = sum(entry.get('carbs', 0) for entry in entries)
        total_fat = sum(entry.get('fat', 0) for entry in entries)
        
        # Get user's daily target
        user = await db.users.find_one({"id": user_id})
        daily_target = user.get('daily_calorie_target', 2000) if user else 2000
        
        return {
            "date": date,
            "total_calories": total_calories,
            "total_protein": total_protein,
            "total_carbs": total_carbs,
            "total_fat": total_fat,
            "daily_target": daily_target,
            "remaining_calories": daily_target - total_calories,
            "entries_count": len(entries)
        }
        
    except Exception as e:
        logger.error(f"Error getting daily summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()