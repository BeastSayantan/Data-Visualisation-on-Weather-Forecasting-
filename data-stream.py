import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import time
from fpdf import FPDF

# OpenWeatherMap API configuration
API_KEY = '752548700f63c9f1b6464703c03a2c06'  # Replace with your OpenWeatherMap API key

# Predefined list of cities
CITIES = ["Mumbai", "Delhi", "Srinagar", "Kerala", "Chennai", "Bangalore"]

# Streamlit page configuration
st.set_page_config(page_title="Real-Time Weather Dashboard", page_icon="🌤️", layout="wide")

# Function to fetch weather data for a given city
def fetch_weather(city):
    api_url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(api_url)
    if response.status_code == 200:
        data = response.json()
        return {
            'city': city,
            'timestamp': pd.Timestamp.now(),
            'temperature': data['main']['temp'],
            'humidity': data['main']['humidity'],
            'pressure': data['main']['pressure'],
            'description': data['weather'][0]['description'].capitalize()
        }
    else:
        st.error(f"Failed to fetch data for {city}.")
        return None

# Initialize session state
if 'weather_data' not in st.session_state:
    st.session_state.weather_data = pd.DataFrame(columns=['city', 'timestamp', 'temperature', 'humidity', 'pressure', 'description'])
if 'streaming' not in st.session_state:
    st.session_state.streaming = False

# Title
st.title("🌤️ Real-Time Multi-City Weather Dashboard")

# User selects cities
selected_cities = st.multiselect("Select Cities", CITIES, default=["Mumbai"])

# Start/Stop buttons
col1, col2 = st.columns(2)
with col1:
    if st.button('Start Streaming', disabled=st.session_state.streaming):
        st.session_state.streaming = True
with col2:
    if st.button('Stop Streaming', disabled=not st.session_state.streaming):
        st.session_state.streaming = False

# Chart type selection
chart_type = st.selectbox("Select Chart Type", options=["Line Chart", "Bar Chart", "Scatter Plot"])

# Placeholder for the chart
chart_placeholder = st.empty()

# Function to update data for selected cities
def update_data():
    new_data = [fetch_weather(city) for city in selected_cities]
    new_data = [d for d in new_data if d]  # Remove None values
    if new_data:
        st.session_state.weather_data = pd.concat(
            [st.session_state.weather_data, pd.DataFrame(new_data)],
            ignore_index=True
        )
        # Keep only the latest 100 data points for performance
        st.session_state.weather_data = st.session_state.weather_data.tail(100)

# Live data update loop
while st.session_state.streaming:
    update_data()
    if not st.session_state.weather_data.empty:
        if chart_type == "Line Chart":
            fig = px.line(
                st.session_state.weather_data,
                x='timestamp',
                y='temperature',
                color='city',
                title='Real-Time Temperature',
                labels={'temperature': 'Temperature (°C)', 'timestamp': 'Time'}
            )
        elif chart_type == "Bar Chart":
            fig = px.bar(
                st.session_state.weather_data,
                x='timestamp',
                y='temperature',
                color='city',
                title='Real-Time Temperature',
                labels={'temperature': 'Temperature (°C)', 'timestamp': 'Time'}
            )
        elif chart_type == "Scatter Plot":
            fig = px.scatter(
                st.session_state.weather_data,
                x='temperature',
                y='humidity',
                color='city',
                title='Temperature vs. Humidity',
                labels={'temperature': 'Temperature (°C)', 'humidity': 'Humidity (%)'}
            )

        fig.update_layout(xaxis_title='Time', yaxis_title='Value')
        chart_placeholder.plotly_chart(fig, use_container_width=True)
        time.sleep(10)  # Update every 10 seconds

# Generate text summary
def generate_summary():
    summary = """**Weather Summary:**\n"""
    latest_data = st.session_state.weather_data.groupby("city").last().reset_index()
    for _, row in latest_data.iterrows():
        summary += f"- {row['city']}: {row['temperature']}°C, {row['humidity']}% Humidity, {row['pressure']} hPa, {row['description']}\n"
    return summary

# Display summary
st.markdown(generate_summary())

# Generate PDF report
def generate_pdf():
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", style='B', size=16)
    pdf.cell(200, 10, "Real-Time Weather Report", ln=True, align='C')
    pdf.ln(10)
    
    pdf.set_font("Arial", size=12)
    latest_data = st.session_state.weather_data.groupby("city").last().reset_index()
    for _, row in latest_data.iterrows():
        pdf.cell(0, 10, f"City: {row['city']}", ln=True)
        pdf.cell(0, 10, f"Temperature: {row['temperature']}°C", ln=True)
        pdf.cell(0, 10, f"Humidity: {row['humidity']}%", ln=True)
        pdf.cell(0, 10, f"Pressure: {row['pressure']} hPa", ln=True)
        pdf.cell(0, 10, f"Weather: {row['description']}", ln=True)
        pdf.ln(5)
    
    pdf_filename = "weather_report.pdf"
    pdf.output(pdf_filename)
    return pdf_filename

# Download button for PDF report
if st.button("Download Weather Report as PDF"):
    pdf_file = generate_pdf()
    with open(pdf_file, "rb") as f:
        st.download_button("Download PDF", f, file_name="Weather_Report.pdf", mime="application/pdf")
