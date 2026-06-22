# AI-Based Plant Growth Monitoring and Yield Prediction System

An intelligent agriculture system that combines **IoT sensor data** (soil moisture, temperature, humidity, light intensity) with **Machine Learning** to monitor plant growth, predict crop yield, and provide irrigation and fertilization recommendations.

## Features

- Real-time environmental monitoring via IoT sensors (simulated or manual input)
- **Plant image analysis** — upload photos; AI vision assesses growth from foliage color & coverage
- **Dynamic image-based yield prediction** — upload plant photo; yield computed from foliage metrics (ML + formula)
- ML-based sensor yield prediction (Random Forest, secondary)
- Growth health assessment and scoring
- Automated alerts for critical conditions
- Irrigation and fertilization recommendations
- Interactive web dashboard with trend charts

## Tech Stack

| Layer    | Technology                          |
|----------|-------------------------------------|
| Frontend | HTML, CSS, JavaScript, Chart.js   |
| Backend  | Python, Flask                       |
| Database | SQLite                              |
| ML       | Pandas, scikit-learn, joblib        |

## Project Structure

```
plant-growth-system/
├── app.py                 # Flask application & API
├── requirements.txt
├── database/db.py         # SQLite operations
├── models/
│   ├── train_model.py     # Train yield prediction model
│   └── yield_predictor.py # Predictions & recommendations
├── services/
│   └── sensor_simulator.py
├── templates/index.html
├── static/css/style.css
├── static/js/dashboard.js
└── data/                  # Database & training CSV (auto-created)
```

## Setup & Run

1. **Install dependencies**

   ```bash
   cd plant-growth-system
   pip install -r requirements.txt
   ```

2. **Start the application**

   ```bash
   python app.py
   ```

3. Open **http://127.0.0.1:5000** in your browser.

4. **Sign in** or **register** a new account. Demo credentials:
   - Email: `demo@agrifarm.com`
   - Password: `demo123`

## Pages

| Page | URL | Description |
|------|-----|-------------|
| Home | `/` | Welcome & features |
| Login | `/login` | User sign in |
| Register | `/register` | Create account |
| Overview | `/dashboard` | Farm summary |
| Live Monitoring | `/dashboard/monitoring` | Real-time sensors & charts |
| Yield Prediction | `/dashboard/prediction` | ML forecast |
| Plant Image Analysis | `/dashboard/plant-analysis` | Upload photo → growth assessment |
| IoT Sensors | `/dashboard/sensors` | Submit/simulate data |
| Alerts | `/dashboard/alerts` | Environmental warnings |
| Analytics | `/dashboard/analytics` | History & charts |
| Settings | `/dashboard/settings` | Profile & logout |

## API Endpoints

| Method | Endpoint                 | Description                    |
|--------|--------------------------|--------------------------------|
| GET    | `/api/readings`          | Recent sensor readings         |
| POST   | `/api/sensor/simulate`   | Simulate IoT sensor data       |
| POST   | `/api/sensor/submit`     | Submit real sensor readings    |
| GET    | `/api/predict/latest`    | Latest yield prediction        |
| GET    | `/api/alerts`            | Recent alerts                  |

## Hardware Integration

Connect physical IoT sensors and POST readings to `/api/sensor/submit`:

```json
{
  "soil_moisture": 55.2,
  "temperature": 28.5,
  "humidity": 65.0,
  "light_intensity": 720
}
```

## Academic Context

Developed as per MCA project requirements: precision agriculture using AI and IoT for data-driven farming decisions.
