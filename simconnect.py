from flask import Flask, jsonify, render_template
from SimConnect import *
import requests
import time


app = Flask(__name__)


# -----------------------------
# SIMCONNECT
# -----------------------------

sm = SimConnect()
aq = AircraftRequests(sm, _time=100)



# -----------------------------
# STARTUP CALLSIGN INPUT
# -----------------------------

VATSIM_CALLSIGN = input(
    "Enter your VATSIM callsign: "
).strip().upper()


print(
    "Using VATSIM callsign:",
    VATSIM_CALLSIGN
)



# -----------------------------
# ROUTES
# -----------------------------

@app.route("/")
def home():
    return render_template("index.html")



# -----------------------------
# HELPERS
# -----------------------------

def clean(value):

    if value is None:
        return None

    if isinstance(value, bytes):
        return (
            value
            .decode(
                "utf-8",
                errors="ignore"
            )
            .replace("\x00", "")
            .strip()
        )

    return value



# -----------------------------
# VATSIM CACHE
# -----------------------------

vatsim_cache = {

    "time": 0,

    "data": {}

}



def get_vatsim():

    global vatsim_cache


    # cache for 10 seconds
    if time.time() - vatsim_cache["time"] < 10:

        return vatsim_cache["data"]



    try:


        vatsim = requests.get(
            "https://data.vatsim.net/v3/vatsim-data.json",
            timeout=5
        ).json()



        for pilot in vatsim.get("pilots", []):


            if pilot.get(
                "callsign",
                ""
            ).upper() == VATSIM_CALLSIGN:


                fp = pilot.get(
                    "flight_plan"
                ) or {}



                vatsim_cache = {

                    "time": time.time(),

                    "data": {

                        "callsign":
                            VATSIM_CALLSIGN,


                        "flight_number":
                            VATSIM_CALLSIGN,


                        "from":
                            fp.get(
                                "departure"
                            ),


                        "to":
                            fp.get(
                                "arrival"
                            ),


                        "route":
                            fp.get(
                                "route"
                            ),


                        "cruise_altitude":
                            fp.get(
                                "altitude"
                            )

                    }
                }


                return vatsim_cache["data"]



        print(
            "VATSIM pilot not found:",
            VATSIM_CALLSIGN
        )



    except Exception as e:

        print(
            "VATSIM error:",
            e
        )


    return vatsim_cache["data"]




# -----------------------------
# OVERLAY JSON
# -----------------------------

@app.route("/data")
def data():

    try:


        vatsim = get_vatsim()



        return jsonify({


            # VATSIM

            "callsign":
                vatsim.get(
                    "callsign"
                ),


            "flight_number":
                vatsim.get(
                    "flight_number"
                ),


            "from":
                vatsim.get(
                    "from"
                ),


            "to":
                vatsim.get(
                    "to"
                ),


            "route":
                vatsim.get(
                    "route"
                ),



            # AIRCRAFT

            "aircraft":
                clean(
                    aq.get(
                        "TITLE"
                    )
                ),



            # LIVE SIM DATA

            "altitude":
                round(
                    aq.get(
                        "PLANE_ALTITUDE"
                    ),
                    0
                ),


            "ias":
                round(
                    aq.get(
                        "AIRSPEED_INDICATED"
                    ),
                    0
                ),


            "ground_speed":
                round(
                    aq.get(
                        "GROUND_VELOCITY"
                    )
                    * 1.94384,
                    0
                ),


            "vertical_speed":
                round(
                    aq.get(
                        "VERTICAL_SPEED"
                    ),
                    0
                ),


            "heading":
                round(
                    aq.get(
                        "PLANE_HEADING_DEGREES_TRUE"
                    )
                    * 57.2958,
                    0
                )

        })


    except Exception as e:


        return jsonify({

            "error": str(e)

        })



# -----------------------------
# START SERVER
# -----------------------------

app.run(
    host="0.0.0.0",
    port=5000
)