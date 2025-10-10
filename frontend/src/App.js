import React, { useState, useEffect, useRef, createContext, useContext } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route, Navigate, useNavigate, Link } from "react-router-dom";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext(null);

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check for saved user in localStorage
    const savedUser = localStorage.getItem('noorvion_user');
    if (savedUser) {
      setUser(JSON.parse(savedUser));
    }
    setLoading(false);
  }, []);

  const login = (userData) => {
    setUser(userData);
    localStorage.setItem('noorvion_user', JSON.stringify(userData));
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem('noorvion_user');
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => useContext(AuthContext);

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-spinner"></div>
      </div>
    );
  }
  
  return user ? children : <Navigate to="/auth" />;
};

// Home/Dashboard Component
const Home = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [foodLog, setFoodLog] = useState([]);
  const [activeTab, setActiveTab] = useState('home');

  useEffect(() => {
    if (user) {
      loadDailySummary();
      loadFoodLog();
    }
  }, [user]);

  const loadDailySummary = async () => {
    try {
      const response = await axios.get(`${API}/food/summary/${user.id}`);
      setSummary(response.data);
    } catch (error) {
      console.error('Error loading summary:', error);
    }
  };

  const loadFoodLog = async () => {
    try {
      const today = new Date().toISOString().split('T')[0];
      const response = await axios.get(`${API}/food/log/${user.id}?date=${today}`);
      setFoodLog(response.data);
    } catch (error) {
      console.error('Error loading food log:', error);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  const caloriesPercentage = summary ? Math.min((summary.total_calories / summary.daily_target) * 100, 100) : 0;
  const isOverTarget = summary && summary.total_calories > summary.daily_target;

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="header-content">
          <img 
            src="https://noorvion.com/wp-content/uploads/2025/09/Icon-Nurvion-Logo-Design.png" 
            alt="Noorvion Logo" 
            className="app-logo"
          />
          <h1 className="app-title">Noorvion Fitness</h1>
        </div>
      </header>

      {/* Main Content */}
      <main className="main-content">
        {/* Calorie Progress Card */}
        <div className="progress-card">
          <div className="progress-header">
            <h2 className="heading-3">Today's Progress</h2>
            <p className="caption">{new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' })}</p>
          </div>
          
          <div className="calorie-ring-container">
            <svg className="calorie-ring" viewBox="0 0 200 200">
              <circle
                cx="100"
                cy="100"
                r="80"
                fill="none"
                stroke="rgba(24, 24, 24, 0.1)"
                strokeWidth="16"
              />
              <circle
                cx="100"
                cy="100"
                r="80"
                fill="none"
                stroke={isOverTarget ? "#ff4444" : "#34C759"}
                strokeWidth="16"
                strokeDasharray={`${caloriesPercentage * 5.026} 502.6`}
                strokeLinecap="round"
                transform="rotate(-90 100 100)"
              />
            </svg>
            <div className="calorie-ring-text">
              <div className="calories-consumed">{summary?.total_calories.toFixed(0) || 0}</div>
              <div className="calories-label">/ {summary?.daily_target.toFixed(0) || 2000} cal</div>
            </div>
          </div>

          {summary && (
            <div className="calories-remaining">
              {summary.remaining_calories >= 0 ? (
                <p className="body-medium" style={{ color: '#34C759' }}>
                  {summary.remaining_calories.toFixed(0)} calories remaining
                </p>
              ) : (
                <p className="body-medium" style={{ color: '#ff4444' }}>
                  {Math.abs(summary.remaining_calories).toFixed(0)} calories over target
                </p>
              )}
            </div>
          )}

          {/* Macros Summary */}
          {summary && (
            <div className="macros-grid">
              <div className="macro-item">
                <div className="macro-value">{summary.total_protein.toFixed(0)}g</div>
                <div className="macro-label">Protein</div>
              </div>
              <div className="macro-item">
                <div className="macro-value">{summary.total_carbs.toFixed(0)}g</div>
                <div className="macro-label">Carbs</div>
              </div>
              <div className="macro-item">
                <div className="macro-value">{summary.total_fat.toFixed(0)}g</div>
                <div className="macro-label">Fat</div>
              </div>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="action-buttons">
          <button 
            className="btn-primary"
            onClick={() => navigate('/scan')}
          >
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
              <circle cx="12" cy="13" r="4"></circle>
            </svg>
            Scan Food
          </button>
        </div>

        {/* Food Log */}
        <div className="food-log-section">
          <h3 className="heading-4">Today's Meals</h3>
          
          {foodLog.length === 0 ? (
            <div className="empty-state">
              <p className="body-medium">No meals logged today</p>
              <p className="caption">Scan your first meal to get started!</p>
            </div>
          ) : (
            <div className="food-log-list">
              {foodLog.map((entry) => (
                <div key={entry.id} className="food-log-item">
                  {entry.image_base64 && (
                    <img 
                      src={`data:image/jpeg;base64,${entry.image_base64}`} 
                      alt={entry.food_name}
                      className="food-thumbnail"
                    />
                  )}
                  <div className="food-info">
                    <h4 className="body-large">{entry.food_name}</h4>
                    <p className="caption">{entry.portion_info}</p>
                    <div className="food-macros-mini">
                      <span>{entry.calories.toFixed(0)} cal</span>
                      <span>P: {entry.protein.toFixed(0)}g</span>
                      <span>C: {entry.carbs.toFixed(0)}g</span>
                      <span>F: {entry.fat.toFixed(0)}g</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Profile Card */}
        <div className="profile-card">
          <h3 className="heading-4">Profile</h3>
          <div className="profile-info">
            <div className="profile-row">
              <span className="body-medium">Email:</span>
              <span className="body-medium">{user?.email}</span>
            </div>
            <div className="profile-row">
              <span className="body-medium">Daily Target:</span>
              <span className="body-medium">{user?.daily_calorie_target.toFixed(0)} cal</span>
            </div>
            <div className="profile-row">
              <span className="body-medium">Goal:</span>
              <span className="body-medium">{user?.goal}</span>
            </div>
          </div>
          <button className="btn-secondary" onClick={handleLogout}>
            Logout
          </button>
        </div>

        {/* About Section */}
        <div className="about-section">
          <h3 className="heading-4">About Noorvion Fitness</h3>
          <p className="body-medium">Developed by <strong>Noorvion</strong></p>
          <p className="body-small">AI-powered calorie tracking for a healthier you</p>
          <a href="https://noorvion.com" target="_blank" rel="noopener noreferrer" className="link-text">
            Visit noorvion.com
          </a>
        </div>
      </main>

      {/* Bottom Navigation */}
      <nav className="bottom-nav">
        <button 
          className={`nav-item ${activeTab === 'home' ? 'active' : ''}`}
          onClick={() => setActiveTab('home')}
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
            <polyline points="9 22 9 12 15 12 15 22"></polyline>
          </svg>
          <span className="caption">Home</span>
        </button>
        <button 
          className="nav-item nav-item-scan"
          onClick={() => navigate('/scan')}
        >
          <div className="scan-button-circle">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
              <circle cx="12" cy="13" r="4"></circle>
            </svg>
          </div>
        </button>
        <button 
          className={`nav-item ${activeTab === 'profile' ? 'active' : ''}`}
          onClick={() => setActiveTab('profile')}
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
            <circle cx="12" cy="7" r="4"></circle>
          </svg>
          <span className="caption">Profile</span>
        </button>
      </nav>
    </div>
  );
};

// Food Scanner Component
const FoodScanner = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [scanMode, setScanMode] = useState(null); // 'camera' or 'upload'
  const [imagePreview, setImagePreview] = useState(null);
  const [imageBase64, setImageBase64] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const fileInputRef = useRef(null);

  const startCamera = async () => {
    try {
      setError(null);
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { facingMode: 'environment' } 
      });
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
        setIsCameraActive(true);
      }
    } catch (err) {
      console.error('Error accessing camera:', err);
      setError('Unable to access camera. Please check permissions.');
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsCameraActive(false);
  };

  const captureImage = () => {
    if (videoRef.current) {
      const canvas = document.createElement('canvas');
      canvas.width = videoRef.current.videoWidth;
      canvas.height = videoRef.current.videoHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(videoRef.current, 0, 0);
      
      const imageDataUrl = canvas.toDataURL('image/jpeg', 0.8);
      const base64 = imageDataUrl.split(',')[1];
      
      setImagePreview(imageDataUrl);
      setImageBase64(base64);
      stopCamera();
      setScanMode(null);
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        const base64 = reader.result.split(',')[1];
        setImagePreview(reader.result);
        setImageBase64(base64);
        setScanMode(null);
      };
      reader.readAsDataURL(file);
    }
  };

  const analyzeImage = async () => {
    if (!imageBase64) return;
    
    setAnalyzing(true);
    setError(null);
    
    try {
      const response = await axios.post(`${API}/food/analyze`, {
        image_base64: imageBase64,
        user_id: user.id
      });
      
      setResult(response.data);
    } catch (err) {
      console.error('Error analyzing image:', err);
      setError('Failed to analyze image. Please try again.');
    } finally {
      setAnalyzing(false);
    }
  };

  const logFood = async () => {
    if (!result) return;
    
    try {
      await axios.post(`${API}/food/log`, {
        user_id: user.id,
        food_name: result.food_name,
        calories: result.calories,
        protein: result.protein,
        carbs: result.carbs,
        fat: result.fat,
        image_base64: imageBase64,
        portion_info: result.portion_info
      });
      
      navigate('/');
    } catch (err) {
      console.error('Error logging food:', err);
      setError('Failed to log food. Please try again.');
    }
  };

  const resetScanner = () => {
    setImagePreview(null);
    setImageBase64(null);
    setResult(null);
    setError(null);
    setScanMode(null);
    stopCamera();
  };

  useEffect(() => {
    if (scanMode === 'camera') {
      startCamera();
    }
    
    return () => {
      stopCamera();
    };
  }, [scanMode]);

  return (
    <div className="scanner-container">
      <header className="scanner-header">
        <button className="back-button" onClick={() => navigate('/')}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
        </button>
        <h2 className="heading-3">Scan Food</h2>
        <div style={{ width: '24px' }}></div>
      </header>

      <div className="scanner-content">
        {!scanMode && !imagePreview && (
          <div className="scan-mode-selector">
            <h3 className="heading-4">Choose Input Method</h3>
            <button className="btn-primary" onClick={() => setScanMode('camera')}>
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
                <circle cx="12" cy="13" r="4"></circle>
              </svg>
              Take Photo
            </button>
            <button className="btn-secondary" onClick={() => fileInputRef.current?.click()}>
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="17 8 12 3 7 8"></polyline>
                <line x1="12" y1="3" x2="12" y2="15"></line>
              </svg>
              Upload Image
            </button>
            <input 
              ref={fileInputRef}
              type="file" 
              accept="image/*" 
              onChange={handleFileUpload}
              style={{ display: 'none' }}
            />
          </div>
        )}

        {scanMode === 'camera' && (
          <div className="camera-view">
            <video 
              ref={videoRef}
              autoPlay 
              playsInline
              className="camera-video"
              style={{ display: isCameraActive ? 'block' : 'none' }}
            />
            {isCameraActive && (
              <div className="camera-controls">
                <button className="btn-secondary" onClick={() => setScanMode(null)}>
                  Cancel
                </button>
                <button className="capture-button" onClick={captureImage}>
                  <div className="capture-button-inner"></div>
                </button>
              </div>
            )}
          </div>
        )}

        {imagePreview && !result && (
          <div className="image-preview-section">
            <img src={imagePreview} alt="Food preview" className="image-preview" />
            {error && <p className="error-message">{error}</p>}
            <div className="preview-actions">
              <button className="btn-secondary" onClick={resetScanner}>
                Retake
              </button>
              <button 
                className="btn-primary" 
                onClick={analyzeImage}
                disabled={analyzing}
              >
                {analyzing ? 'Analyzing...' : 'Analyze Food'}
              </button>
            </div>
          </div>
        )}

        {result && (
          <div className="result-section">
            <img src={imagePreview} alt="Food" className="result-image" />
            
            <div className="result-card">
              <h3 className="heading-3">{result.food_name}</h3>
              <p className="body-medium">{result.portion_info}</p>
              
              <div className="result-calories">
                <div className="calories-big">{result.calories.toFixed(0)}</div>
                <div className="calories-label">calories</div>
              </div>

              <div className="result-macros">
                <div className="result-macro-item">
                  <div className="macro-circle" style={{ background: '#34C759' }}>
                    <span className="body-large">{result.protein.toFixed(0)}g</span>
                  </div>
                  <span className="caption">Protein</span>
                </div>
                <div className="result-macro-item">
                  <div className="macro-circle" style={{ background: '#007AFF' }}>
                    <span className="body-large">{result.carbs.toFixed(0)}g</span>
                  </div>
                  <span className="caption">Carbs</span>
                </div>
                <div className="result-macro-item">
                  <div className="macro-circle" style={{ background: '#FF9500' }}>
                    <span className="body-large">{result.fat.toFixed(0)}g</span>
                  </div>
                  <span className="caption">Fat</span>
                </div>
              </div>

              {error && <p className="error-message">{error}</p>}

              <div className="result-actions">
                <button className="btn-secondary" onClick={resetScanner}>
                  Scan Another
                </button>
                <button className="btn-primary" onClick={logFood}>
                  Add to Log
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Auth Component (Login/Register)
const Auth = () => {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    age: '',
    gender: 'male',
    height: '',
    weight: '',
    goal_weight: '',
    activity_level: 'moderate',
    goal: 'maintain'
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      if (isLogin) {
        const response = await axios.post(`${API}/auth/login`, {
          email: formData.email,
          password: formData.password
        });
        login(response.data);
        navigate('/');
      } else {
        const response = await axios.post(`${API}/auth/register`, {
          ...formData,
          age: parseInt(formData.age),
          height: parseFloat(formData.height),
          weight: parseFloat(formData.weight),
          goal_weight: formData.goal_weight ? parseFloat(formData.goal_weight) : null
        });
        login(response.data);
        navigate('/');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  return (
    <div className="auth-container">
      <div className="auth-header">
        <img 
          src="https://noorvion.com/wp-content/uploads/2025/09/Icon-Nurvion-Logo-Design.png" 
          alt="Noorvion Logo" 
          className="auth-logo"
        />
        <h1 className="brand-display-small">Noorvion Fitness</h1>
        <p className="body-large">AI-Powered Calorie Tracker</p>
      </div>

      <div className="auth-card">
        <div className="auth-tabs">
          <button 
            className={`auth-tab ${isLogin ? 'active' : ''}`}
            onClick={() => setIsLogin(true)}
          >
            Login
          </button>
          <button 
            className={`auth-tab ${!isLogin ? 'active' : ''}`}
            onClick={() => setIsLogin(false)}
          >
            Sign Up
          </button>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          <div className="form-group">
            <label className="body-medium">Email</label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
              className="form-input"
              placeholder="your@email.com"
            />
          </div>

          <div className="form-group">
            <label className="body-medium">Password</label>
            <input
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              required
              className="form-input"
              placeholder="••••••••"
            />
          </div>

          {!isLogin && (
            <>
              <div className="form-row">
                <div className="form-group">
                  <label className="body-medium">Age</label>
                  <input
                    type="number"
                    name="age"
                    value={formData.age}
                    onChange={handleChange}
                    required
                    className="form-input"
                    placeholder="25"
                  />
                </div>
                <div className="form-group">
                  <label className="body-medium">Gender</label>
                  <select
                    name="gender"
                    value={formData.gender}
                    onChange={handleChange}
                    required
                    className="form-input"
                  >
                    <option value="male">Male</option>
                    <option value="female">Female</option>
                  </select>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label className="body-medium">Height (cm)</label>
                  <input
                    type="number"
                    name="height"
                    value={formData.height}
                    onChange={handleChange}
                    required
                    className="form-input"
                    placeholder="170"
                  />
                </div>
                <div className="form-group">
                  <label className="body-medium">Weight (kg)</label>
                  <input
                    type="number"
                    name="weight"
                    value={formData.weight}
                    onChange={handleChange}
                    required
                    className="form-input"
                    placeholder="70"
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="body-medium">Goal Weight (kg) - Optional</label>
                <input
                  type="number"
                  name="goal_weight"
                  value={formData.goal_weight}
                  onChange={handleChange}
                  className="form-input"
                  placeholder="65"
                />
              </div>

              <div className="form-group">
                <label className="body-medium">Activity Level</label>
                <select
                  name="activity_level"
                  value={formData.activity_level}
                  onChange={handleChange}
                  required
                  className="form-input"
                >
                  <option value="sedentary">Sedentary (Little or no exercise)</option>
                  <option value="light">Light (Exercise 1-3 days/week)</option>
                  <option value="moderate">Moderate (Exercise 3-5 days/week)</option>
                  <option value="active">Active (Exercise 6-7 days/week)</option>
                  <option value="very_active">Very Active (Physical job or training twice/day)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="body-medium">Goal</label>
                <select
                  name="goal"
                  value={formData.goal}
                  onChange={handleChange}
                  required
                  className="form-input"
                >
                  <option value="lose">Lose Weight</option>
                  <option value="maintain">Maintain Weight</option>
                  <option value="gain">Gain Weight</option>
                </select>
              </div>
            </>
          )}

          {error && <p className="error-message">{error}</p>}

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Please wait...' : (isLogin ? 'Login' : 'Create Account')}
          </button>
        </form>
      </div>
    </div>
  );
};

// Main App Component
function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/auth" element={<Auth />} />
          <Route path="/" element={<ProtectedRoute><Home /></ProtectedRoute>} />
          <Route path="/scan" element={<ProtectedRoute><FoodScanner /></ProtectedRoute>} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;