from flask import Flask, render_template, jsonify, request
import pandas as pd
import os

app = Flask(__name__)

# ==========================================
# FILE PATHS
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CWR_FILE = os.path.join(BASE_DIR, "Soybean_Kharif_CWR.csv")
WEATHER_FILE = os.path.join(
    BASE_DIR,
    "Input data weather data file for ETo calculation 2013 to 2023.csv"
)

# ==========================================
# GEOSERVER SETTINGS
# ==========================================
GEOSERVER_URL = "http://localhost:8080/geoserver"
WORKSPACE = "CWR_pbn"

# ==========================================
# LOAD CSV FILE
# ==========================================
def load_csv(path):
    try:
        if os.path.exists(path) and os.path.getsize(path) > 0:
            df = pd.read_csv(path)
            print(f"Loaded: {os.path.basename(path)}")
            return df
        else:
            print(f"Missing: {os.path.basename(path)}")
            return pd.DataFrame()

    except Exception as e:
        print("CSV Error:", e)
        return pd.DataFrame()


# Load Data Once
cwr_df = load_csv(CWR_FILE)
weather_df = load_csv(WEATHER_FILE)

# ==========================================
# HOME PAGE
# ==========================================
@app.route('/')
def home():
    return render_template("index.html")


# ==========================================
# GET CWR DATA
# ==========================================
@app.route('/data')
def data():

    if cwr_df.empty:
        return jsonify([])

    year = request.args.get("year")
    month = request.args.get("month")

    df = cwr_df.copy()

    # Optional Filters
    if year and "Year" in df.columns:
        df = df[df["Year"].astype(str) == str(year)]

    if month and "Month" in df.columns:
        df = df[df["Month"].astype(str) == str(month)]

    return jsonify(df.fillna("").to_dict(orient="records"))


# ==========================================
# GET WEATHER DATA
# ==========================================
@app.route('/weather')
def weather():

    if weather_df.empty:
        return jsonify([])

    year = request.args.get("year")
    month = request.args.get("month")

    df = weather_df.copy()

    if year and "Year" in df.columns:
        df = df[df["Year"].astype(str) == str(year)]

    if month and "Month" in df.columns:
        df = df[df["Month"].astype(str) == str(month)]

    return jsonify(df.fillna("").to_dict(orient="records"))


# ==========================================
# SUMMARY CARDS
# ==========================================
@app.route('/summary')
def summary():

    result = {
        "records": 0,
        "avg_cwr": 0,
        "max_cwr": 0,
        "min_cwr": 0,
        "workspace": WORKSPACE
    }

    if not cwr_df.empty:

        result["records"] = len(cwr_df)

        num_cols = cwr_df.select_dtypes(include="number").columns

        if len(num_cols) > 0:

            col = num_cols[0]

            result["avg_cwr"] = round(cwr_df[col].mean(), 2)
            result["max_cwr"] = round(cwr_df[col].max(), 2)
            result["min_cwr"] = round(cwr_df[col].min(), 2)

    return jsonify(result)


# ==========================================
# GEOSERVER LAYER INFO
# ==========================================
@app.route('/layer')
def layer():

    year = request.args.get("year", "2013")
    month = request.args.get("month", "6")

    layer_name = f"{WORKSPACE}:CWR_{year}_{month}"

    wms_url = (
        f"{GEOSERVER_URL}/{WORKSPACE}/wms?"
        f"service=WMS&version=1.1.0&request=GetMap"
        f"&layers={layer_name}"
        f"&styles="
        f"&bbox=75,18,78,21"
        f"&width=900&height=600"
        f"&srs=EPSG:4326"
        f"&format=image/png"
        f"&transparent=true"
    )

    legend = (
        f"{GEOSERVER_URL}/wms?"
        f"REQUEST=GetLegendGraphic"
        f"&FORMAT=image/png"
        f"&LAYER={layer_name}"
    )

    return jsonify({
        "layer": layer_name,
        "wms": wms_url,
        "legend": legend
    })


# ==========================================
# RELOAD CSV DATA
# ==========================================
@app.route('/reload')
def reload_data():

    global cwr_df, weather_df

    cwr_df = load_csv(CWR_FILE)
    weather_df = load_csv(WEATHER_FILE)

    return "Data Reloaded Successfully"


# ==========================================
# RUN APP
# ==========================================
if __name__ == '__main__':
    app.run(debug=True)