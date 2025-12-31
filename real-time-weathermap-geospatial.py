import streamlit as st
import folium
from streamlit_folium import folium_static
import requests
from folium.plugins import HeatMap
import pydeck as pdk
import datetime
import pandas as pd
from meteostat import Daily, Point
import numpy as np
import plotly.express as px
import streamlit.components.v1 as components
from skyfield.api import load, Topos
import ssl
import certifi
from astropy.time import Time
from astropy.coordinates import get_sun, EarthLocation, AltAz
from astropy.coordinates import solar_system_ephemeris, get_body
import astropy.units as u

# OpenWeatherMap API key (Replace with your own)
zAPI_KEY = "752548700f63c9f1b6464703c03a2c06"
BASE_URL = "http://api.openweathermap.org/data/2.5/weather"

# Function to get weather data for a given city
def get_weather_data(lat, lon):
    params = {"lat": lat, "lon": lon, "appid": API_KEY, "units": "metric"}
    response = requests.get(BASE_URL, params=params)
    if response.status_code == 200:
        data = response.json()
        return {
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "weather": data["weather"][0]["description"].title(),
            "city": data["name"],
        }
    return None

# Function to get historical weather data using Meteostat
def get_historical_weather(lat, lon):
    start = datetime.datetime.today() - datetime.timedelta(days=5)
    end = datetime.datetime.today()
    location = Point(lat, lon)
    data = Daily(location, start, end)
    data = data.fetch()
    if data.empty:
        return pd.DataFrame()
    history_data = pd.DataFrame({
        "date": data.index.strftime('%Y-%m-%d'),
        "temperature": data["tavg"],
        "humidity": data["rhum"] if "rhum" in data.columns else None
    })
    return history_data

# AI-Powered Weather Anomaly Detection
def detect_anomalies(data):
    if data.empty:
        return []
    threshold = data["temperature"].mean() + 2 * data["temperature"].std()
    anomalies = data[data["temperature"] > threshold]
    return anomalies

CITIES = {
    "Mumbai": [19.076, 72.8777],
    "Delhi": [28.6139, 77.2090],
    "New York": [40.7128, -74.0060],
    "London": [51.5074, -0.1278],
    "Tokyo": [35.6895, 139.6917]
}

st.title("🌍 Real-Time Weather Map with 3D Globe, Live Animations & AI Insights")

map_center = [20.5937, 78.9629]
zoom_level = 3

selected_city = st.selectbox("Select a city:", list(CITIES.keys()))
if selected_city:
    lat, lon = CITIES[selected_city]
    weather = get_weather_data(lat, lon)
    map_center = [lat, lon]
    zoom_level = 6
    if weather:
        st.write(f"### {weather['city']} Weather Update")
        st.write(f"🌡️ Temperature: {weather['temperature']}°C")
        st.write(f"💧 Humidity: {weather['humidity']}%")
        st.write(f"☁️ Condition: {weather['weather']}")
    else:
        st.error("Failed to retrieve weather data.")

m = folium.Map(location=map_center, zoom_start=zoom_level, tiles="cartodbpositron")
heat_data = []
for city, coords in CITIES.items():
    weather = get_weather_data(coords[0], coords[1])
    if weather:
        popup_text = f"""
        <b>{weather['city']}</b><br>
        🌡️ Temp: {weather['temperature']}°C<br>
        💧 Humidity: {weather['humidity']}%<br>
        ☁️ Condition: {weather['weather']}
        """
        folium.Marker(coords, popup=popup_text, tooltip=city).add_to(m)
        heat_data.append([coords[0], coords[1], weather["temperature"]])

if heat_data:
    HeatMap(heat_data, min_opacity=0.5, radius=25, blur=15, max_zoom=1).add_to(m)

folium_static(m)

st.subheader("3D Weather Globe")
layer = pdk.Layer(
    "ScatterplotLayer",
    data=[{"lat": coords[0], "lon": coords[1], "temp": get_weather_data(coords[0], coords[1])["temperature"]} for city, coords in CITIES.items()],
    get_position=["lon", "lat"],
    get_radius="temp * 1000",
    get_color="[255, (255 - temp * 5), 0, 160]",
    pickable=True,
)
view_state = pdk.ViewState(latitude=map_center[0], longitude=map_center[1], zoom=zoom_level, pitch=50)
st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip={"text": "{lat}, {lon}: {temp}°C"}))

st.subheader("📊 Weather Trends & AI Anomaly Detection")
historical_data = get_historical_weather(lat, lon)
if not historical_data.empty:
    st.line_chart(historical_data.set_index("date"))
    st.write("### Insights")
    avg_temp = historical_data["temperature"].mean()
    avg_humidity = historical_data["humidity"].mean()
    st.write(f"🔹 Average Temperature (last 5 days): {avg_temp:.2f}°C")
    st.write(f"🔹 Average Humidity (last 5 days): {avg_humidity:.2f}%")
    anomalies = detect_anomalies(historical_data)
    if not anomalies.empty:
        st.warning("⚠️ Anomalies detected in temperature trends!")
        st.write(anomalies)
else:
    st.write("No historical data available.")

# Get Sun & Moon Positions Without Skyfield
observer = EarthLocation(lat=lat*u.deg, lon=lon*u.deg, height=0*u.m)
time = Time.now()
altaz = AltAz(obstime=time, location=observer)

sun_altaz = get_sun(time).transform_to(altaz)
with solar_system_ephemeris.set('builtin'):
    moon_altaz = get_body('moon', time).transform_to(altaz)


astro_data = {
    "body": ["Sun", "Moon"],
    "altitude": [sun_altaz.alt.deg, moon_altaz.alt.deg],
    "azimuth": [sun_altaz.az.deg, moon_altaz.az.deg]
}
astro_df = pd.DataFrame(astro_data)
st.subheader("🌞🌙 Live Sun & Moon Position")
fig = px.scatter_polar(astro_df, r="altitude", theta="azimuth", text="body", size=[30, 20], title="Real-time Sun & Moon Position")
st.plotly_chart(fig)

# Animated Wind Flow Simulation
st.subheader("🌬️ Animated Wind Flow")
wind_html = """
<iframe src="https://embed.windy.com/embed2.html?lat=20.59&lon=78.96&zoom=3&level=surface&overlay=wind&menu=&message=true&marker=&calendar=now&pressure=&type=map&location=coordinates&detail=&detailLat=0&detailLon=0&metricWind=m/s&metricTemp=%C2%B0C&radarRange=-1" width="100%" height="500px"></iframe>
"""
components.html(wind_html, height=500)
