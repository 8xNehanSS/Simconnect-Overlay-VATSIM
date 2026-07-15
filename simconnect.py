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

USEVATSIM = input(
    "Do you want to use VATSIM data? (y/n): "
).strip().lower() == "y"

promptText = "Enter your callsign: " if not USEVATSIM else "Enter your VATSIM callsign: "

CALLSIGN = input(
    promptText
).strip().upper()

LOCAL_FROM = ""
LOCAL_TO = ""
LOCAL_ROUTE = ""

if not USEVATSIM:
    LOCAL_FROM = input("Enter departure airport: ").strip().upper()
    LOCAL_TO = input("Enter destination airport: ").strip().upper()
    LOCAL_ROUTE = input("Enter route: ").strip().upper()

logText = "Using VATSIM data" if USEVATSIM else "Using local data"

print(
    logText + ":",
    CALLSIGN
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
            ).upper() == CALLSIGN:


                fp = pilot.get(
                    "flight_plan"
                ) or {}



                vatsim_cache = {

                    "time": time.time(),

                    "data": {

                        "callsign":
                            CALLSIGN,


                        "flight_number":
                            CALLSIGN,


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
            CALLSIGN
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

        resCallSign = ""
        resFlightNumber = ""
        resFrom = ""
        resTo = ""
        resRoute = ""

        if not USEVATSIM:
            resCallSign = CALLSIGN
            resFlightNumber = CALLSIGN
            resFrom = LOCAL_FROM
            resTo = LOCAL_TO
            resRoute = LOCAL_ROUTE
        else:
            vatsim = get_vatsim()
            resCallSign = vatsim.get(
                "callsign"
            )
            resFlightNumber = vatsim.get(
                "flight_number"
            )
            resFrom = vatsim.get(
                "from"
            )
            resTo = vatsim.get(
                "to"
            )
            resRoute = vatsim.get(
                "route"
            )



        return jsonify({


            # VATSIM

            "callsign":
                resCallSign,

            "flight_number":
                resFlightNumber,


            "from":
                resFrom,


            "to":
                resTo,


            "route":
                resRoute,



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
                        "INDICATED_ALTITUDE"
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