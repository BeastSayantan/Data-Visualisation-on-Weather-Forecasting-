import streamlit as st
import pandas as pd
import requests
from prophet import Prophet
import plotly.express as px
import datetime
from fpdf import FPDF

# OpenWeatherMap API Configuration
API_KEY = "752548700f63c9f1b6464703c03a2c06"  # Replace with your API key
API_URL = "http://api.openweathermap.org/data/2.5/forecast"

# Function to fetch historical weather data for a city
def fetch_historical_weather(city):
    url = f"{API_URL}?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        weather_data = []
        
        for entry in data['list']:  # Loop through forecast data
            weather_data.append({
                "timestamp": entry["dt_txt"],
                "temperature": entry["main"]["temp"]
            })
        
        df = pd.DataFrame(weather_data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.rename(columns={"timestamp": "ds", "temperature": "y"})  # Prophet requires "ds" and "y"
        return df
    
    else:
        st.error(f"⚠️ Failed to fetch data for {city}. Try again later.")
        return None

# Function to generate text-based summary
def generate_summary(city, forecast):
    latest_temp = forecast["yhat"].iloc[-1]
    summary = f"Weather forecast for {city}: Expected temperature is {latest_temp:.2f}°C."
    return summary

# Function to generate and download a PDF report
def generate_pdf_report(city, forecast, key):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    pdf.cell(200, 10, f"Weather Report for {city}", ln=True, align='C')
    pdf.ln(10)
    
    for index, row in forecast.iterrows():
        pdf.cell(200, 10, f"Date: {row['ds']} - Predicted Temp: {row['yhat']:.2f}°C", ln=True)
    
    pdf.output(f"weather_report_{city}.pdf")
    st.success(f"📄 Report for {city} generated successfully!")
    with open(f"weather_report_{city}.pdf", "rb") as f:
        st.download_button("Download Report", f, file_name=f"weather_report_{city}.pdf", key=key)

# Streamlit UI
st.title("🌤️ AI-Powered Weather Forecasting")

# City Selection (Single & Comparison Mode)
cities = ["Mumbai", "Delhi", "Srinagar", "Kerala", "Bengaluru", "Hyderabad"]  # Add more cities
col1, col2 = st.columns(2)
with col1:
    city1 = st.selectbox("🏙️ Select First City:", cities, key="city1")
with col2:
    city2 = st.selectbox("🏙️ Select Second City (Optional):", ["None"] + cities, key="city2")

# Hourly vs. Daily Forecast Toggle
forecast_type = st.radio("⏳ Select Forecast Type:", ["Hourly", "Daily"], horizontal=True)

# Fetch and process weather data for City 1
df1 = fetch_historical_weather(city1)

def process_forecast(df, city, forecast_type):
    model = Prophet()
    model.fit(df)
    future = model.make_future_dataframe(periods=7 * 24, freq="H")  # 7-day hourly forecast
    forecast = model.predict(future)
    
    if forecast_type == "Daily":
        forecast["ds"] = forecast["ds"].dt.date  # Keep only date
        forecast = forecast.groupby("ds").mean().reset_index()  # Aggregate to daily avg
    
    summary = generate_summary(city, forecast)
    st.write(summary)
    generate_pdf_report(city, forecast, key=f"report_{city}")
    
    return forecast

if df1 is not None:
    forecast1 = process_forecast(df1, city1, forecast_type)
    
    fig1 = px.line(forecast1, x="ds", y="yhat", 
                   labels={"ds": "Date", "yhat": "Predicted Temperature (°C)"},
                   title=f"🌡️ Temperature Forecast for {city1}",
                   hover_data={"yhat": ":.2f", "ds": "|%Y-%m-%d %H:%M"},
                   markers=True)
    st.plotly_chart(fig1, use_container_width=True)

if city2 != "None":
    df2 = fetch_historical_weather(city2)
    if df2 is not None:
        forecast2 = process_forecast(df2, city2, forecast_type)
        
        fig2 = px.line(forecast2, x="ds", y="yhat", 
                       labels={"ds": "Date", "yhat": "Predicted Temperature (°C)"},
                       title=f"🌡️ Temperature Forecast for {city2}",
                       hover_data={"yhat": ":.2f", "ds": "|%Y-%m-%d %H:%M"},
                       markers=True)
        st.plotly_chart(fig2, use_container_width=True)

        # Comparison Graph
        merged_forecast = pd.merge(forecast1, forecast2, on="ds", suffixes=(f"_{city1}", f"_{city2}"))
        fig_compare = px.line(merged_forecast, x="ds", y=[f"yhat_{city1}", f"yhat_{city2}"],
                              labels={"ds": "Date", "value": "Predicted Temperature (°C)"},
                              title=f"🌍 Temperature Comparison: {city1} vs {city2}",
                              markers=True)
        fig_compare.update_traces(mode="lines+markers")
        st.plotly_chart(fig_compare, use_container_width=True)
