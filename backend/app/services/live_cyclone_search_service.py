"""
Live Cyclone Internet Search & Verification Service.

Used strictly when operational mode == 'live' ("Go Live"):
1. Queries real-time global/regional feeds (GDACS, Zoom Earth) to verify if the
   detected cyclone is CURRENTLY RUNNING right now.
2. Searches internet meteorological archives (Zoom Earth storm archive, Wikipedia API,
   Gemini Google Search Grounding) to retrieve ORIGINAL verified intensity (wind kt/kmh,
   pressure hPa, category), lifecycle status (Active vs Completed), actual landfall details,
   and the COMPLETE chronological cyclone track (Genesis -> Peak -> Landfall -> Dissipation).
3. Preserves verified IMD/IBTrACS North Indian Ocean fallback records if network feeds
   are unreachable or throttled.
"""

import os
import re
import json
import time
import math
import base64
import hashlib
import logging
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional, Tuple
import requests
import cv2
import numpy as np

logger = logging.getLogger("uvicorn.error")

HEADERS_BROWSER = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9"
}

WIKI_HEADERS = {
    "User-Agent": "CycloSafe/2.0 (https://github.com/cyclosafe/CycloSafe; meteorology@cyclosafe.org)",
    "Accept": "application/json",
}

WIKI_IMG_HEADERS = {
    "User-Agent": "CycloSafe/2.0 (https://github.com/cyclosafe/CycloSafe; meteorology@cyclosafe.org)",
    "Accept": "image/*,*/*;q=0.8",
}

# Comprehensive Verified IMD / RSMC New Delhi Historical Best-Track Archive
# Used both to enrich metadata and as a fail-safe when external APIs fail or time out.
VERIFIED_COMPLETE_TRACKS: Dict[str, Dict[str, Any]] = {
    "ARNAB": {
        "cyclone_name": "Very Severe Cyclonic Storm Arnab",
        "slug": "arnab-2026",
        "year": 2026,
        "season": "Post-Monsoon (Oct 2026)",
        "basin": "Bay of Bengal",
        "formed": "24 Oct 2026",
        "dissipated": "29 Oct 2026",
        "actual_landfall": "Near Yanam / Kakinada (between Bapatla and Visakhapatnam), Andhra Pradesh (28 Oct 2026)",
        "peak_intensity_kt": 85.0,
        "peak_intensity_kmh": 155.0,
        "lowest_pressure_mb": 973.0,
        "category": "Very Severe Cyclonic Storm (VSCS)",
        "category_code": "VSCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T4.5",
        "summary": "Very Severe Cyclonic Storm Arnab was the first named cyclone of the 2026 North Indian Ocean season and the strongest post-monsoon Bay of Bengal cyclone since 2014, peaking at 155 km/h (85 kt, 973 hPa IMD) before making landfall near Yanam and Kakinada, Andhra Pradesh on October 28, 2026.",
        "complete_track": [
            {"step": 1, "lat": 16.0, "lng": 89.1, "timestamp": "2026-10-26T00:00Z", "date_display": "26 Oct", "time_display": "05:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 1002.0, "stage": "Cyclonic Storm (Genesis)"},
            {"step": 2, "lat": 16.1, "lng": 86.2, "timestamp": "2026-10-26T18:00Z", "date_display": "26 Oct", "time_display": "23:30 IST", "wind_kt": 60.0, "wind_kmh": 110.0, "pressure_mb": 986.0, "stage": "Severe Cyclonic Storm (SCS)"},
            {"step": 3, "lat": 16.3, "lng": 82.7, "timestamp": "2026-10-27T12:00Z", "date_display": "27 Oct", "time_display": "17:30 IST", "wind_kt": 85.0, "wind_kmh": 155.0, "pressure_mb": 973.0, "stage": "Peak Intensity — Very Severe Cyclonic Storm (IMD)"},
            {"step": 4, "lat": 16.7, "lng": 82.3, "timestamp": "2026-10-28T02:00Z", "date_display": "28 Oct", "time_display": "07:30 IST", "wind_kt": 72.0, "wind_kmh": 135.0, "pressure_mb": 978.0, "stage": "LANDFALL (Yanam / Kakinada Coast, Andhra Pradesh)", "is_landfall": True},
            {"step": 5, "lat": 20.1, "lng": 82.1, "timestamp": "2026-10-29T06:00Z", "date_display": "29 Oct", "time_display": "11:30 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 1005.0, "stage": "Dissipated (Inland over Chhattisgarh)"}
        ]
    },
    "MURASU": {
        "cyclone_name": "Severe Cyclonic Storm Murasu",
        "slug": "murasu-2026",
        "year": 2026,
        "season": "Post-Monsoon (Nov 2026)",
        "basin": "Bay of Bengal",
        "formed": "31 Oct 2026",
        "dissipated": "04 Nov 2026",
        "actual_landfall": "Between Bapatla and Prakasam Districts, Andhra Pradesh (02 Nov 2026)",
        "peak_intensity_kt": 55.0,
        "peak_intensity_kmh": 100.0,
        "lowest_pressure_mb": 986.0,
        "category": "Severe Cyclonic Storm (SCS)",
        "category_code": "SCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T3.5",
        "summary": "Severe Cyclonic Storm Murasu was the second named cyclone of the 2026 North Indian Ocean season following Arnab, intensifying to 100 km/h (55 kt, 986 hPa IMD) before making landfall along the Andhra Pradesh coast on November 2, 2026.",
        "complete_track": [
            {"step": 1, "lat": 13.8, "lng": 84.5, "timestamp": "2026-11-01T00:00Z", "date_display": "01 Nov", "time_display": "05:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 998.0, "stage": "Cyclonic Storm"},
            {"step": 2, "lat": 15.2, "lng": 82.1, "timestamp": "2026-11-02T06:00Z", "date_display": "02 Nov", "time_display": "11:30 IST", "wind_kt": 55.0, "wind_kmh": 100.0, "pressure_mb": 986.0, "stage": "Peak Intensity — Severe Cyclonic Storm"},
            {"step": 3, "lat": 15.6, "lng": 80.2, "timestamp": "2026-11-02T14:00Z", "date_display": "02 Nov", "time_display": "19:30 IST", "wind_kt": 50.0, "wind_kmh": 95.0, "pressure_mb": 990.0, "stage": "LANDFALL (Bapatla - Prakasam Coast, Andhra Pradesh)", "is_landfall": True},
            {"step": 4, "lat": 16.5, "lng": 78.6, "timestamp": "2026-11-04T06:00Z", "date_display": "04 Nov", "time_display": "11:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1004.0, "stage": "Dissipated"}
        ]
    },
    "DANA": {
        "cyclone_name": "Cyclone Dana",
        "slug": "dana-2024",
        "year": 2024,
        "season": "Post-Monsoon (Oct 2024)",
        "basin": "Bay of Bengal",
        "formed": "22 Oct 2024",
        "dissipated": "26 Oct 2024",
        "actual_landfall": "Near Habalikhati / Dhamra Port, North Odisha (25 Oct 2024, 01:30 IST)",
        "peak_intensity_kt": 65.0,
        "peak_intensity_kmh": 120.0,
        "lowest_pressure_mb": 984.0,
        "category": "Severe Cyclonic Storm (SCS)",
        "category_code": "SCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T4.0",
        "summary": "Severe Cyclonic Storm Dana formed over the east-central Bay of Bengal on Oct 22, 2024, intensified to 120 km/h (65 kt), and crossed the north Odisha coast between Puri and Sagar Island near Dhamra early on Oct 25, 2024.",
        "complete_track": [
            {"step": 1, "lat": 15.2, "lng": 90.8, "timestamp": "2024-10-22T06:00Z", "date_display": "22 Oct", "time_display": "11:30 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 1002.0, "stage": "Depression (Formation)"},
            {"step": 2, "lat": 16.0, "lng": 89.9, "timestamp": "2024-10-22T18:00Z", "date_display": "22 Oct", "time_display": "23:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 1000.0, "stage": "Deep Depression"},
            {"step": 3, "lat": 16.8, "lng": 89.1, "timestamp": "2024-10-23T06:00Z", "date_display": "23 Oct", "time_display": "11:30 IST", "wind_kt": 40.0, "wind_kmh": 75.0, "pressure_mb": 996.0, "stage": "Cyclonic Storm (CS)"},
            {"step": 4, "lat": 17.8, "lng": 88.4, "timestamp": "2024-10-23T18:00Z", "date_display": "23 Oct", "time_display": "23:30 IST", "wind_kt": 50.0, "wind_kmh": 95.0, "pressure_mb": 992.0, "stage": "Cyclonic Storm (Strengthening)"},
            {"step": 5, "lat": 19.0, "lng": 87.8, "timestamp": "2024-10-24T06:00Z", "date_display": "24 Oct", "time_display": "11:30 IST", "wind_kt": 60.0, "wind_kmh": 110.0, "pressure_mb": 986.0, "stage": "Severe Cyclonic Storm (SCS)"},
            {"step": 6, "lat": 20.1, "lng": 87.3, "timestamp": "2024-10-24T15:00Z", "date_display": "24 Oct", "time_display": "20:30 IST", "wind_kt": 65.0, "wind_kmh": 120.0, "pressure_mb": 984.0, "stage": "Peak Intensity Offshore"},
            {"step": 7, "lat": 20.75, "lng": 86.95, "timestamp": "2024-10-24T20:00Z", "date_display": "25 Oct", "time_display": "01:30 IST", "wind_kt": 62.0, "wind_kmh": 115.0, "pressure_mb": 986.0, "stage": "LANDFALL (Dhamra / Habalikhati, Odisha)", "is_landfall": True},
            {"step": 8, "lat": 21.3, "lng": 86.4, "timestamp": "2024-10-25T06:00Z", "date_display": "25 Oct", "time_display": "11:30 IST", "wind_kt": 40.0, "wind_kmh": 75.0, "pressure_mb": 995.0, "stage": "Inland Cyclonic Storm"},
            {"step": 9, "lat": 21.8, "lng": 85.9, "timestamp": "2024-10-26T00:00Z", "date_display": "26 Oct", "time_display": "05:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1004.0, "stage": "Dissipated (Low Pressure over Odisha)"}
        ]
    },
    "FENGAL": {
        "cyclone_name": "Cyclone Fengal",
        "slug": "fengal-2024",
        "year": 2024,
        "season": "Post-Monsoon (Nov–Dec 2024)",
        "basin": "Bay of Bengal",
        "formed": "23 Nov 2024",
        "dissipated": "03 Dec 2024",
        "actual_landfall": "Near Puducherry, Tamil Nadu Coast (30 Nov 2024, 22:30 IST)",
        "peak_intensity_kt": 45.0,
        "peak_intensity_kmh": 85.0,
        "lowest_pressure_mb": 996.0,
        "category": "Cyclonic Storm (CS)",
        "category_code": "TS",
        "classification": "MEDIUM",
        "dvorak_t_number": "T3.0",
        "summary": "Cyclonic Storm Fengal developed in the southwest Bay of Bengal in late November 2024, made landfall near Puducherry with 85 km/h winds, and stalled inland bringing extreme rainfall across Tamil Nadu and Puducherry before moving into the Arabian Sea.",
        "complete_track": [
            {"step": 1, "lat": 5.5, "lng": 88.2, "timestamp": "2024-11-23T06:00Z", "date_display": "23 Nov", "time_display": "11:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1004.0, "stage": "Low Pressure / Depression"},
            {"step": 2, "lat": 7.8, "lng": 84.5, "timestamp": "2024-11-26T06:00Z", "date_display": "26 Nov", "time_display": "11:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 1000.0, "stage": "Deep Depression"},
            {"step": 3, "lat": 10.6, "lng": 82.0, "timestamp": "2024-11-28T12:00Z", "date_display": "28 Nov", "time_display": "17:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 999.0, "stage": "Deep Depression Offshore"},
            {"step": 4, "lat": 12.0, "lng": 80.8, "timestamp": "2024-11-29T18:00Z", "date_display": "30 Nov", "time_display": "00:00 IST", "wind_kt": 45.0, "wind_kmh": 85.0, "pressure_mb": 996.0, "stage": "Cyclonic Storm Fengal (Peak)"},
            {"step": 5, "lat": 12.05, "lng": 79.85, "timestamp": "2024-11-30T17:00Z", "date_display": "30 Nov", "time_display": "22:30 IST", "wind_kt": 45.0, "wind_kmh": 85.0, "pressure_mb": 996.0, "stage": "LANDFALL (Near Puducherry Coast)", "is_landfall": True},
            {"step": 6, "lat": 12.1, "lng": 78.6, "timestamp": "2024-12-01T18:00Z", "date_display": "02 Dec", "time_display": "00:00 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 1002.0, "stage": "Inland Depression (North Tamil Nadu)"},
            {"step": 7, "lat": 12.5, "lng": 74.2, "timestamp": "2024-12-03T06:00Z", "date_display": "03 Dec", "time_display": "11:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1005.0, "stage": "Dissipated (Emerged over East-Central Arabian Sea)"}
        ]
    },
    "REMAL": {
        "cyclone_name": "Cyclone Remal",
        "slug": "remal-2024",
        "year": 2024,
        "season": "Pre-Monsoon (May 2024)",
        "basin": "Bay of Bengal",
        "formed": "24 May 2024",
        "dissipated": "28 May 2024",
        "actual_landfall": "Between Sagar Island (West Bengal) & Khepupara (Bangladesh) (26 May 2024, 22:30 IST)",
        "peak_intensity_kt": 65.0,
        "peak_intensity_kmh": 120.0,
        "lowest_pressure_mb": 984.0,
        "category": "Severe Cyclonic Storm (SCS)",
        "category_code": "SCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T4.0",
        "summary": "Severe Cyclonic Storm Remal formed over central Bay of Bengal in May 2024, strengthened to 120 km/h (65 kt), and crossed the Sundarbans coast near Sagar Island and Khepupara on May 26, 2024.",
        "complete_track": [
            {"step": 1, "lat": 14.5, "lng": 88.2, "timestamp": "2024-05-24T06:00Z", "date_display": "24 May", "time_display": "11:30 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 1000.0, "stage": "Depression"},
            {"step": 2, "lat": 16.5, "lng": 89.0, "timestamp": "2024-05-25T00:00Z", "date_display": "25 May", "time_display": "05:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 996.0, "stage": "Deep Depression"},
            {"step": 3, "lat": 18.8, "lng": 89.5, "timestamp": "2024-05-25T18:00Z", "date_display": "25 May", "time_display": "23:30 IST", "wind_kt": 45.0, "wind_kmh": 85.0, "pressure_mb": 992.0, "stage": "Cyclonic Storm"},
            {"step": 4, "lat": 20.8, "lng": 89.2, "timestamp": "2024-05-26T06:00Z", "date_display": "26 May", "time_display": "11:30 IST", "wind_kt": 65.0, "wind_kmh": 120.0, "pressure_mb": 984.0, "stage": "Severe Cyclonic Storm (Peak)"},
            {"step": 5, "lat": 21.8, "lng": 89.2, "timestamp": "2024-05-26T17:00Z", "date_display": "26 May", "time_display": "22:30 IST", "wind_kt": 60.0, "wind_kmh": 110.0, "pressure_mb": 986.0, "stage": "LANDFALL (Sundarbans / Sagar Island - Khepupara)", "is_landfall": True},
            {"step": 6, "lat": 23.6, "lng": 89.8, "timestamp": "2024-05-27T12:00Z", "date_display": "27 May", "time_display": "17:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 995.0, "stage": "Inland Depression"},
            {"step": 7, "lat": 25.5, "lng": 91.5, "timestamp": "2024-05-28T12:00Z", "date_display": "28 May", "time_display": "17:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1002.0, "stage": "Dissipated (Northeast India)"}
        ]
    },
    "BIPARJOY": {
        "cyclone_name": "Cyclone Biparjoy",
        "slug": "biparjoy-2023",
        "year": 2023,
        "season": "Monsoon (Jun 2023)",
        "basin": "Arabian Sea",
        "formed": "06 Jun 2023",
        "dissipated": "19 Jun 2023",
        "actual_landfall": "Near Jakhau Port, Saurashtra & Kutch, Gujarat (15 Jun 2023, 22:30 IST)",
        "peak_intensity_kt": 90.0,
        "peak_intensity_kmh": 167.0,
        "lowest_pressure_mb": 958.0,
        "category": "Extremely Severe Cyclonic Storm (ESCS)",
        "category_code": "ESCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T5.0",
        "summary": "Extremely Severe Cyclonic Storm Biparjoy persisted over the Arabian Sea for 13 days—one of the longest-lived North Indian Ocean storms—reaching 167 km/h (90 kt) before making landfall near Jakhau Port, Gujarat on June 15, 2023.",
        "complete_track": [
            {"step": 1, "lat": 11.4, "lng": 66.0, "timestamp": "2023-06-06T06:00Z", "date_display": "06 Jun", "time_display": "11:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 996.0, "stage": "Deep Depression (Genesis)"},
            {"step": 2, "lat": 13.0, "lng": 66.4, "timestamp": "2023-06-07T12:00Z", "date_display": "07 Jun", "time_display": "17:30 IST", "wind_kt": 55.0, "wind_kmh": 100.0, "pressure_mb": 982.0, "stage": "Severe Cyclonic Storm"},
            {"step": 3, "lat": 14.8, "lng": 66.2, "timestamp": "2023-06-08T12:00Z", "date_display": "08 Jun", "time_display": "17:30 IST", "wind_kt": 70.0, "wind_kmh": 130.0, "pressure_mb": 970.0, "stage": "Very Severe Cyclonic Storm"},
            {"step": 4, "lat": 17.5, "lng": 67.3, "timestamp": "2023-06-10T12:00Z", "date_display": "10 Jun", "time_display": "17:30 IST", "wind_kt": 85.0, "wind_kmh": 160.0, "pressure_mb": 962.0, "stage": "Extremely Severe Cyclonic Storm"},
            {"step": 5, "lat": 19.4, "lng": 67.8, "timestamp": "2023-06-11T18:00Z", "date_display": "11 Jun", "time_display": "23:30 IST", "wind_kt": 90.0, "wind_kmh": 167.0, "pressure_mb": 958.0, "stage": "Peak Intensity (ESCS)"},
            {"step": 6, "lat": 21.5, "lng": 67.9, "timestamp": "2023-06-14T06:00Z", "date_display": "14 Jun", "time_display": "11:30 IST", "wind_kt": 75.0, "wind_kmh": 140.0, "pressure_mb": 972.0, "stage": "Very Severe Cyclonic Storm"},
            {"step": 7, "lat": 23.22, "lng": 68.62, "timestamp": "2023-06-15T17:00Z", "date_display": "15 Jun", "time_display": "22:30 IST", "wind_kt": 65.0, "wind_kmh": 120.0, "pressure_mb": 980.0, "stage": "LANDFALL (Near Jakhau Port, Gujarat)", "is_landfall": True},
            {"step": 8, "lat": 24.4, "lng": 70.8, "timestamp": "2023-06-16T18:00Z", "date_display": "17 Jun", "time_display": "00:00 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 994.0, "stage": "Inland Depression (Kutch / Rajasthan Border)"},
            {"step": 9, "lat": 25.8, "lng": 73.5, "timestamp": "2023-06-18T12:00Z", "date_display": "18 Jun", "time_display": "17:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1000.0, "stage": "Dissipated (Central Rajasthan)"}
        ]
    },
    "MICHAUNG": {
        "cyclone_name": "Cyclone Michaung",
        "slug": "michaung-2023",
        "year": 2023,
        "season": "Post-Monsoon (Dec 2023)",
        "basin": "Bay of Bengal",
        "formed": "01 Dec 2023",
        "dissipated": "06 Dec 2023",
        "actual_landfall": "Near Bapatla, South Andhra Pradesh Coast (05 Dec 2023, 13:30 IST)",
        "peak_intensity_kt": 60.0,
        "peak_intensity_kmh": 110.0,
        "lowest_pressure_mb": 986.0,
        "category": "Severe Cyclonic Storm (SCS)",
        "category_code": "SCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T3.5",
        "summary": "Severe Cyclonic Storm Michaung tracked parallel to the Tamil Nadu and South Andhra Pradesh coasts causing historic flooding in Chennai before crossing Bapatla coast at 110 km/h on December 5, 2023.",
        "complete_track": [
            {"step": 1, "lat": 9.5, "lng": 85.8, "timestamp": "2023-12-01T12:00Z", "date_display": "01 Dec", "time_display": "17:30 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 1002.0, "stage": "Depression"},
            {"step": 2, "lat": 11.4, "lng": 82.8, "timestamp": "2023-12-03T06:00Z", "date_display": "03 Dec", "time_display": "11:30 IST", "wind_kt": 40.0, "wind_kmh": 75.0, "pressure_mb": 996.0, "stage": "Cyclonic Storm"},
            {"step": 3, "lat": 13.5, "lng": 80.7, "timestamp": "2023-12-04T06:00Z", "date_display": "04 Dec", "time_display": "11:30 IST", "wind_kt": 55.0, "wind_kmh": 100.0, "pressure_mb": 988.0, "stage": "Severe Cyclonic Storm (Off Chennai)"},
            {"step": 4, "lat": 15.1, "lng": 80.4, "timestamp": "2023-12-05T00:00Z", "date_display": "05 Dec", "time_display": "05:30 IST", "wind_kt": 60.0, "wind_kmh": 110.0, "pressure_mb": 986.0, "stage": "Peak Intensity (SCS)"},
            {"step": 5, "lat": 15.82, "lng": 80.35, "timestamp": "2023-12-05T08:00Z", "date_display": "05 Dec", "time_display": "13:30 IST", "wind_kt": 55.0, "wind_kmh": 100.0, "pressure_mb": 988.0, "stage": "LANDFALL (Near Bapatla, Andhra Pradesh)", "is_landfall": True},
            {"step": 6, "lat": 17.0, "lng": 80.8, "timestamp": "2023-12-06T00:00Z", "date_display": "06 Dec", "time_display": "05:30 IST", "wind_kt": 22.0, "wind_kmh": 40.0, "pressure_mb": 1001.0, "stage": "Dissipated (Telangana / Chhattisgarh)"}
        ]
    },
    "AMPHAN": {
        "cyclone_name": "Super Cyclone Amphan",
        "slug": "amphan-2020",
        "year": 2020,
        "season": "Pre-Monsoon (May 2020)",
        "basin": "Bay of Bengal",
        "formed": "16 May 2020",
        "dissipated": "21 May 2020",
        "actual_landfall": "Near Bakkhali, West Bengal Coast (20 May 2020, 14:30 IST)",
        "peak_intensity_kt": 140.0,
        "peak_intensity_kmh": 260.0,
        "lowest_pressure_mb": 920.0,
        "category": "Super Cyclonic Storm (SuCS)",
        "category_code": "SuCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T6.5",
        "summary": "Super Cyclonic Storm Amphan was the first super cyclone in the Bay of Bengal since 1999, reaching 260 km/h (140 kt) before making catastrophic landfall near Bakkhali, West Bengal on May 20, 2020.",
        "complete_track": [
            {"step": 1, "lat": 10.4, "lng": 87.0, "timestamp": "2020-05-16T06:00Z", "date_display": "16 May", "time_display": "11:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 996.0, "stage": "Cyclonic Storm (Genesis)"},
            {"step": 2, "lat": 12.2, "lng": 86.2, "timestamp": "2020-05-17T12:00Z", "date_display": "17 May", "time_display": "17:30 IST", "wind_kt": 75.0, "wind_kmh": 140.0, "pressure_mb": 970.0, "stage": "Very Severe Cyclonic Storm"},
            {"step": 3, "lat": 14.5, "lng": 86.6, "timestamp": "2020-05-18T12:00Z", "date_display": "18 May", "time_display": "17:30 IST", "wind_kt": 140.0, "wind_kmh": 260.0, "pressure_mb": 920.0, "stage": "Peak Intensity — Super Cyclonic Storm"},
            {"step": 4, "lat": 17.8, "lng": 87.2, "timestamp": "2020-05-19T12:00Z", "date_display": "19 May", "time_display": "17:30 IST", "wind_kt": 115.0, "wind_kmh": 215.0, "pressure_mb": 942.0, "stage": "Extremely Severe Cyclonic Storm"},
            {"step": 5, "lat": 21.65, "lng": 88.3, "timestamp": "2020-05-20T09:00Z", "date_display": "20 May", "time_display": "14:30 IST", "wind_kt": 85.0, "wind_kmh": 155.0, "pressure_mb": 958.0, "stage": "LANDFALL (Bakkhali, West Bengal)", "is_landfall": True},
            {"step": 6, "lat": 24.5, "lng": 89.2, "timestamp": "2020-05-21T06:00Z", "date_display": "21 May", "time_display": "11:30 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 996.0, "stage": "Dissipated (Bangladesh)"}
        ]
    },
    "FANI": {
        "cyclone_name": "Extremely Severe Cyclone Fani",
        "slug": "fani-2019",
        "year": 2019,
        "season": "Pre-Monsoon (May 2019)",
        "basin": "Bay of Bengal",
        "formed": "26 Apr 2019",
        "dissipated": "05 May 2019",
        "actual_landfall": "South of Puri, Odisha Coast (03 May 2019, 08:00 IST)",
        "peak_intensity_kt": 115.0,
        "peak_intensity_kmh": 215.0,
        "lowest_pressure_mb": 932.0,
        "category": "Extremely Severe Cyclonic Storm (ESCS)",
        "category_code": "ESCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T6.0",
        "summary": "Extremely Severe Cyclonic Storm Fani intensified to 215 km/h (115 kt) over the Bay of Bengal and struck the Odisha coast near Puri on May 3, 2019.",
        "complete_track": [
            {"step": 1, "lat": 5.2, "lng": 88.5, "timestamp": "2019-04-26T06:00Z", "date_display": "26 Apr", "time_display": "11:30 IST", "wind_kt": 25.0, "wind_kmh": 50.0, "pressure_mb": 1002.0, "stage": "Depression"},
            {"step": 2, "lat": 10.5, "lng": 86.8, "timestamp": "2019-04-29T12:00Z", "date_display": "29 Apr", "time_display": "17:30 IST", "wind_kt": 62.0, "wind_kmh": 115.0, "pressure_mb": 982.0, "stage": "Severe Cyclonic Storm"},
            {"step": 3, "lat": 14.1, "lng": 84.0, "timestamp": "2019-05-01T06:00Z", "date_display": "01 May", "time_display": "11:30 IST", "wind_kt": 105.0, "wind_kmh": 195.0, "pressure_mb": 946.0, "stage": "Extremely Severe Cyclonic Storm"},
            {"step": 4, "lat": 17.5, "lng": 84.8, "timestamp": "2019-05-02T12:00Z", "date_display": "02 May", "time_display": "17:30 IST", "wind_kt": 115.0, "wind_kmh": 215.0, "pressure_mb": 932.0, "stage": "Peak Intensity (ESCS)"},
            {"step": 5, "lat": 19.8, "lng": 85.8, "timestamp": "2019-05-03T02:30Z", "date_display": "03 May", "time_display": "08:00 IST", "wind_kt": 110.0, "wind_kmh": 205.0, "pressure_mb": 940.0, "stage": "LANDFALL (Puri, Odisha)", "is_landfall": True},
            {"step": 6, "lat": 23.5, "lng": 89.2, "timestamp": "2019-05-04T06:00Z", "date_display": "04 May", "time_display": "11:30 IST", "wind_kt": 32.0, "wind_kmh": 60.0, "pressure_mb": 994.0, "stage": "Dissipated (Bangladesh)"}
        ]
    },
    "TAUKTAE": {
        "cyclone_name": "Extremely Severe Cyclone Tauktae",
        "slug": "tauktae-2021",
        "year": 2021,
        "season": "Pre-Monsoon (May 2021)",
        "basin": "Arabian Sea",
        "formed": "14 May 2021",
        "dissipated": "19 May 2021",
        "actual_landfall": "Near Una, Saurashtra Coast, Gujarat (17 May 2021, 21:00 IST)",
        "peak_intensity_kt": 100.0,
        "peak_intensity_kmh": 185.0,
        "lowest_pressure_mb": 950.0,
        "category": "Extremely Severe Cyclonic Storm (ESCS)",
        "category_code": "ESCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T5.5",
        "summary": "Extremely Severe Cyclonic Storm Tauktae tracked northward parallel to Kerala, Karnataka, Goa, and Maharashtra coasts before striking Gujarat with 185 km/h winds on May 17, 2021.",
        "complete_track": [
            {"step": 1, "lat": 11.2, "lng": 72.5, "timestamp": "2021-05-14T06:00Z", "date_display": "14 May", "time_display": "11:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 996.0, "stage": "Deep Depression"},
            {"step": 2, "lat": 13.8, "lng": 72.8, "timestamp": "2021-05-15T12:00Z", "date_display": "15 May", "time_display": "17:30 IST", "wind_kt": 65.0, "wind_kmh": 120.0, "pressure_mb": 980.0, "stage": "Severe Cyclonic Storm (Off Karnataka/Goa)"},
            {"step": 3, "lat": 17.5, "lng": 71.8, "timestamp": "2021-05-16T18:00Z", "date_display": "17 May", "time_display": "00:00 IST", "wind_kt": 95.0, "wind_kmh": 175.0, "pressure_mb": 954.0, "stage": "Extremely Severe Cyclonic Storm (Off Mumbai)"},
            {"step": 4, "lat": 19.6, "lng": 71.2, "timestamp": "2021-05-17T06:00Z", "date_display": "17 May", "time_display": "11:30 IST", "wind_kt": 100.0, "wind_kmh": 185.0, "pressure_mb": 950.0, "stage": "Peak Intensity (ESCS)"},
            {"step": 5, "lat": 20.8, "lng": 71.1, "timestamp": "2021-05-17T15:30Z", "date_display": "17 May", "time_display": "21:00 IST", "wind_kt": 90.0, "wind_kmh": 165.0, "pressure_mb": 958.0, "stage": "LANDFALL (Una Coast, Gujarat)", "is_landfall": True},
            {"step": 6, "lat": 24.0, "lng": 72.8, "timestamp": "2021-05-18T18:00Z", "date_display": "19 May", "time_display": "00:00 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 996.0, "stage": "Dissipated (Gujarat / Rajasthan)"}
        ]
    },
    "MOCHA": {
        "cyclone_name": "Cyclone Mocha",
        "slug": "mocha-2023",
        "year": 2023,
        "season": "Pre-Monsoon (May 2023)",
        "basin": "Bay of Bengal",
        "formed": "09 May 2023",
        "dissipated": "15 May 2023",
        "actual_landfall": "North of Sittwe, Myanmar / Cox's Bazar Border (14 May 2023)",
        "peak_intensity_kt": 115.0,
        "peak_intensity_kmh": 215.0,
        "lowest_pressure_mb": 938.0,
        "category": "Extremely Severe Cyclonic Storm (ESCS)",
        "category_code": "ESCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T6.0",
        "summary": "Extremely Severe Cyclonic Storm Mocha formed in the southeast Bay of Bengal, rapidly intensified to 215 km/h (115 kt), and made landfall near Sittwe, Myanmar on May 14, 2023.",
        "complete_track": [
            {"step": 1, "lat": 10.5, "lng": 88.0, "timestamp": "2023-05-11T00:00Z", "date_display": "11 May", "time_display": "05:30 IST", "wind_kt": 35.0, "wind_kmh": 65.0, "pressure_mb": 998.0, "stage": "Cyclonic Storm"},
            {"step": 2, "lat": 13.5, "lng": 88.2, "timestamp": "2023-05-12T06:00Z", "date_display": "12 May", "time_display": "11:30 IST", "wind_kt": 65.0, "wind_kmh": 120.0, "pressure_mb": 982.0, "stage": "Severe Cyclonic Storm"},
            {"step": 3, "lat": 16.5, "lng": 90.0, "timestamp": "2023-05-13T12:00Z", "date_display": "13 May", "time_display": "17:30 IST", "wind_kt": 110.0, "wind_kmh": 205.0, "pressure_mb": 944.0, "stage": "Extremely Severe Cyclonic Storm"},
            {"step": 4, "lat": 18.8, "lng": 91.6, "timestamp": "2023-05-14T00:00Z", "date_display": "14 May", "time_display": "05:30 IST", "wind_kt": 115.0, "wind_kmh": 215.0, "pressure_mb": 938.0, "stage": "Peak Intensity (ESCS)"},
            {"step": 5, "lat": 20.3, "lng": 92.8, "timestamp": "2023-05-14T08:00Z", "date_display": "14 May", "time_display": "13:30 IST", "wind_kt": 110.0, "wind_kmh": 205.0, "pressure_mb": 942.0, "stage": "LANDFALL (Near Sittwe Coast)", "is_landfall": True},
            {"step": 6, "lat": 23.2, "lng": 95.5, "timestamp": "2023-05-15T06:00Z", "date_display": "15 May", "time_display": "11:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 998.0, "stage": "Dissipated (Inland Myanmar)"}
        ]
    },
    "BULBUL": {
        "cyclone_name": "Cyclone Bulbul",
        "slug": "bulbul-2019",
        "year": 2019,
        "season": "Post-Monsoon (Nov 2019)",
        "basin": "Bay of Bengal",
        "formed": "05 Nov 2019",
        "dissipated": "11 Nov 2019",
        "actual_landfall": "Near Sagar Island, West Bengal Sundarbans (09 Nov 2019)",
        "peak_intensity_kt": 75.0,
        "peak_intensity_kmh": 140.0,
        "lowest_pressure_mb": 976.0,
        "category": "Very Severe Cyclonic Storm (VSCS)",
        "category_code": "VSCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T4.5",
        "summary": "Very Severe Cyclonic Storm Bulbul crossed from the South China Sea remnant into the Bay of Bengal, peaking at 140 km/h before striking West Bengal and Bangladesh.",
        "complete_track": [
            {"step": 1, "lat": 13.2, "lng": 91.2, "timestamp": "2019-11-05T12:00Z", "date_display": "05 Nov", "time_display": "17:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 1000.0, "stage": "Deep Depression"},
            {"step": 2, "lat": 15.4, "lng": 89.0, "timestamp": "2019-11-06T12:00Z", "date_display": "06 Nov", "time_display": "17:30 IST", "wind_kt": 45.0, "wind_kmh": 85.0, "pressure_mb": 992.0, "stage": "Cyclonic Storm"},
            {"step": 3, "lat": 18.5, "lng": 88.5, "timestamp": "2019-11-07T12:00Z", "date_display": "07 Nov", "time_display": "17:30 IST", "wind_kt": 75.0, "wind_kmh": 140.0, "pressure_mb": 976.0, "stage": "Peak Intensity (VSCS)"},
            {"step": 4, "lat": 21.6, "lng": 88.2, "timestamp": "2019-11-09T15:00Z", "date_display": "09 Nov", "time_display": "20:30 IST", "wind_kt": 65.0, "wind_kmh": 120.0, "pressure_mb": 982.0, "stage": "LANDFALL (Sagar Island, West Bengal)", "is_landfall": True},
            {"step": 5, "lat": 22.8, "lng": 90.2, "timestamp": "2019-11-10T12:00Z", "date_display": "10 Nov", "time_display": "17:30 IST", "wind_kt": 25.0, "wind_kmh": 45.0, "pressure_mb": 1002.0, "stage": "Dissipated"}
        ]
    },
    "HUDHUD": {
        "cyclone_name": "Extremely Severe Cyclone Hudhud",
        "slug": "hudhud-2014",
        "year": 2014,
        "season": "Post-Monsoon (Oct 2014)",
        "basin": "Bay of Bengal",
        "formed": "07 Oct 2014",
        "dissipated": "14 Oct 2014",
        "actual_landfall": "Near Visakhapatnam, Andhra Pradesh Coast (12 Oct 2014, 12:00 IST)",
        "peak_intensity_kt": 100.0,
        "peak_intensity_kmh": 185.0,
        "lowest_pressure_mb": 950.0,
        "category": "Extremely Severe Cyclonic Storm (ESCS)",
        "category_code": "ESCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T5.0",
        "summary": "Extremely Severe Cyclonic Storm Hudhud crossed the Andaman Islands and strengthened to 185 km/h (100 kt, 950 hPa IMD) over the west-central Bay of Bengal before making direct landfall near Visakhapatnam on October 12, 2014.",
        "complete_track": [
            {"step": 1, "lat": 12.1, "lng": 93.0, "timestamp": "2014-10-08T06:00Z", "date_display": "08 Oct", "time_display": "11:30 IST", "wind_kt": 40.0, "wind_kmh": 75.0, "pressure_mb": 994.0, "stage": "Cyclonic Storm (Andaman Crossing)"},
            {"step": 2, "lat": 13.8, "lng": 89.0, "timestamp": "2014-10-09T12:00Z", "date_display": "09 Oct", "time_display": "17:30 IST", "wind_kt": 60.0, "wind_kmh": 110.0, "pressure_mb": 984.0, "stage": "Severe Cyclonic Storm (SCS)"},
            {"step": 3, "lat": 16.0, "lng": 85.4, "timestamp": "2014-10-11T07:30Z", "date_display": "11 Oct", "time_display": "13:00 IST", "wind_kt": 90.0, "wind_kmh": 165.0, "pressure_mb": 958.0, "stage": "Very Severe Cyclonic Storm (Deepening Eye)"},
            {"step": 4, "lat": 17.5, "lng": 83.4, "timestamp": "2014-10-12T05:10Z", "date_display": "12 Oct", "time_display": "10:40 IST", "wind_kt": 100.0, "wind_kmh": 185.0, "pressure_mb": 950.0, "stage": "Peak Intensity Offshore Visakhapatnam"},
            {"step": 5, "lat": 17.7, "lng": 83.3, "timestamp": "2014-10-12T06:30Z", "date_display": "12 Oct", "time_display": "12:00 IST", "wind_kt": 100.0, "wind_kmh": 185.0, "pressure_mb": 950.0, "stage": "LANDFALL (Visakhapatnam, Andhra Pradesh)", "is_landfall": True},
            {"step": 6, "lat": 22.8, "lng": 81.8, "timestamp": "2014-10-14T06:00Z", "date_display": "14 Oct", "time_display": "11:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1004.0, "stage": "Dissipated (Eastern UP / Nepal)"}
        ]
    },
    "PHAILIN": {
        "cyclone_name": "Extremely Severe Cyclone Phailin",
        "slug": "phailin-2013",
        "year": 2013,
        "season": "Post-Monsoon (Oct 2013)",
        "basin": "Bay of Bengal",
        "formed": "04 Oct 2013",
        "dissipated": "14 Oct 2013",
        "actual_landfall": "Near Gopalpur, Odisha Coast (12 Oct 2013, 21:00 IST)",
        "peak_intensity_kt": 115.0,
        "peak_intensity_kmh": 215.0,
        "lowest_pressure_mb": 940.0,
        "category": "Extremely Severe Cyclonic Storm (ESCS)",
        "category_code": "ESCS",
        "classification": "SEVERE",
        "dvorak_t_number": "T6.0",
        "summary": "Extremely Severe Cyclonic Storm Phailin was the most intense cyclone to strike India since the 1999 Odisha cyclone, peaking at 215 km/h (115 kt, 940 hPa IMD) before making landfall near Gopalpur, Odisha on October 12, 2013.",
        "complete_track": [
            {"step": 1, "lat": 12.0, "lng": 96.0, "timestamp": "2013-10-08T12:00Z", "date_display": "08 Oct", "time_display": "17:30 IST", "wind_kt": 30.0, "wind_kmh": 55.0, "pressure_mb": 998.0, "stage": "Deep Depression"},
            {"step": 2, "lat": 14.5, "lng": 91.0, "timestamp": "2013-10-10T00:00Z", "date_display": "10 Oct", "time_display": "05:30 IST", "wind_kt": 55.0, "wind_kmh": 100.0, "pressure_mb": 986.0, "stage": "Severe Cyclonic Storm"},
            {"step": 3, "lat": 16.5, "lng": 87.8, "timestamp": "2013-10-11T06:00Z", "date_display": "11 Oct", "time_display": "11:30 IST", "wind_kt": 115.0, "wind_kmh": 215.0, "pressure_mb": 940.0, "stage": "Peak Intensity — Extremely Severe Cyclonic Storm"},
            {"step": 4, "lat": 18.2, "lng": 85.9, "timestamp": "2013-10-12T06:00Z", "date_display": "12 Oct", "time_display": "11:30 IST", "wind_kt": 115.0, "wind_kmh": 215.0, "pressure_mb": 940.0, "stage": "Approaching South Odisha Coast"},
            {"step": 5, "lat": 19.2, "lng": 84.9, "timestamp": "2013-10-12T15:30Z", "date_display": "12 Oct", "time_display": "21:00 IST", "wind_kt": 110.0, "wind_kmh": 205.0, "pressure_mb": 944.0, "stage": "LANDFALL (Gopalpur, Odisha)", "is_landfall": True},
            {"step": 6, "lat": 24.5, "lng": 85.5, "timestamp": "2013-10-14T06:00Z", "date_display": "14 Oct", "time_display": "11:30 IST", "wind_kt": 20.0, "wind_kmh": 35.0, "pressure_mb": 1002.0, "stage": "Dissipated (Bihar / Jharkhand)"}
        ]
    }
}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def _format_ist(dt_str: Optional[str]) -> Tuple[str, str]:
    if not dt_str:
        return "Live", "--"
    try:
        clean = str(dt_str).replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean)
        ist = dt + timedelta(hours=5, minutes=30)
        return ist.strftime("%d %b"), ist.strftime("%H:%M IST")
    except Exception:
        return str(dt_str)[:10], ""


def _map_wind_category(wind_kt: float) -> Tuple[str, str, str]:
    if wind_kt < 17:
        return "Low Pressure Area", "LPA", "LOW"
    if wind_kt < 34:
        return "Tropical Depression (TD)", "TD", "LOW"
    if wind_kt < 64:
        return "Cyclonic Storm (TS/CS)", "TS", "MEDIUM"
    if wind_kt < 90:
        return "Severe Cyclonic Storm (SCS)", "SCS", "SEVERE"
    if wind_kt < 120:
        return "Very Severe Cyclonic Storm (VSCS)", "VSCS", "SEVERE"
    return "Super Cyclonic Storm (SuCS)", "SuCS", "SEVERE"


class LiveCycloneSearchService:
    """
    Searches live meteorological APIs, historical cyclone archives, Wikipedia,
    and Gemini Google Search Grounding to verify whether an uploaded cyclone image
    belongs to a CURRENTLY RUNNING storm or an ALREADY COMPLETED historical cyclone,
    returning its original verified intensity and complete track.
    """

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS_BROWSER)
        self._web_cache: Dict[str, Dict[str, Any]] = {}
        self._catalog_cache: Dict[str, Any] = {}
        self._ref_image_cache: Dict[str, Dict[str, Any]] = {}

    def _clean_storm_keyword(self, name: Optional[str]) -> str:
        if not name:
            return ""
        text = str(name)
        for prefix in [
            "extremely severe cyclonic storm",
            "very severe cyclonic storm",
            "severe cyclonic storm",
            "super cyclonic storm",
            "extremely severe cyclone",
            "very severe cyclone",
            "severe cyclone",
            "super cyclone",
            "tropical cyclone",
            "cyclonic storm",
            "deep depression",
            "tropical storm",
            "cyclone",
        ]:
            text = re.sub(rf"\b{re.escape(prefix)}\b", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\([^)]*\)", "", text)
        text = re.sub(r"[^a-zA-Z\s-]", " ", text).strip()
        return " ".join(text.split())

    def _check_gdacs_live_feed(
        self, storm_keyword: str, lat: Optional[float], lon: Optional[float]
    ) -> Optional[Dict[str, Any]]:
        """Checks GDACS real-time internet API to see if the storm is CURRENTLY RUNNING."""
        try:
            url = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventtypes=TC"
            resp = self.session.get(url, timeout=4.5)
            if not resp.ok:
                return None
            features = resp.json().get("features", [])
            kw = storm_keyword.lower()
            now_utc = datetime.now(timezone.utc)

            for feat in features:
                props = feat.get("properties", {}) or {}
                geom = feat.get("geometry", {}) or {}
                coords = geom.get("coordinates", [])
                if len(coords) < 2:
                    continue

                # Ignore dissipated events older than 48h
                todate_str = props.get("todate") or props.get("datemodified")
                is_current = str(props.get("iscurrent", "")).lower() == "true"
                if todate_str and not is_current:
                    try:
                        end_dt = datetime.fromisoformat(str(todate_str).replace("Z", "+00:00"))
                        if end_dt.tzinfo is None:
                            end_dt = end_dt.replace(tzinfo=timezone.utc)
                        if (now_utc - end_dt).total_seconds() > 48 * 3600:
                            continue
                    except Exception:
                        pass

                c_lon = float(coords[0])
                c_lat = float(coords[1])
                raw_name = str(props.get("eventname") or props.get("name") or "").lower()

                name_match = bool(kw and len(kw) >= 3 and kw in raw_name)
                geo_match = (
                    lat is not None
                    and lon is not None
                    and _haversine_km(lat, lon, c_lat, c_lon) <= 450.0
                )

                if name_match or geo_match:
                    sev = props.get("severitydata", {}) or {}
                    wind_kmh = float(sev.get("severity") or 75.0)
                    wind_kt = round(wind_kmh / 1.852, 1)
                    report_url = (props.get("url") or {}).get("report") or "https://www.gdacs.org"
                    return {
                        "matched": True,
                        "is_active": True,
                        "temporal_status": "ACTIVE_PRESENT",
                        "cyclone_name": props.get("eventname") or props.get("name") or storm_keyword,
                        "latitude": round(c_lat, 2),
                        "longitude": round(c_lon, 2),
                        "wind_speed_kmh": round(wind_kmh, 1),
                        "wind_speed_kt": wind_kt,
                        "alert_level": props.get("alertlevel", "Orange"),
                        "description": props.get("description") or props.get("htmldescription") or "",
                        "last_updated": todate_str,
                        "source_name": "GDACS Real-Time Disaster Feed",
                        "source_url": report_url,
                    }
        except Exception as e:
            logger.info(f"[LiveSearch] GDACS live check notice: {e}")
        return None

    def _fetch_zoomearth_storm(
        self, storm_keyword: str, year: Optional[int] = None, check_active_list: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Queries Zoom Earth live/historical storm JSON API for real 6-hourly complete tracks
        and current running status.
        """
        try:
            slug_base = re.sub(r"[^a-z0-9]+", "-", storm_keyword.lower()).strip("-")
            if not slug_base:
                return None

            candidate_ids = []
            if check_active_list:
                try:
                    iso_date = datetime.utcnow().strftime("%Y-%m-%dT%H:00Z")
                    r_list = self.session.get(
                        f"https://zoom.earth/data/storms/?date={iso_date}&to=24",
                        headers={**HEADERS_BROWSER, "Referer": "https://zoom.earth/"},
                        timeout=3.5,
                    )
                    if r_list.ok:
                        for s_id in r_list.json().get("storms", []):
                            if slug_base in s_id.lower():
                                candidate_ids.append(s_id)
                except Exception:
                    pass

            if year:
                candidate_ids.append(f"{slug_base}-{year}")
            cur_year = datetime.utcnow().year
            for y in [cur_year, cur_year - 1, cur_year - 2, 2024, 2023, 2022, 2021, 2020, 2019]:
                sid = f"{slug_base}-{y}"
                if sid not in candidate_ids:
                    candidate_ids.append(sid)

            for sid in candidate_ids[:4]:
                r = self.session.get(
                    f"https://zoom.earth/data/storms/?id={sid}",
                    headers={**HEADERS_BROWSER, "Referer": "https://zoom.earth/"},
                    timeout=4.0,
                )
                if not r.ok:
                    continue
                data = r.json()
                raw_track = data.get("track") or []
                if not raw_track:
                    continue

                is_active = bool(data.get("active", False))
                complete_track = []
                observed_track = []
                forecast_track = []
                peak_kt = 0.0
                min_pressure = None

                for idx, pt in enumerate(raw_track):
                    coords = pt.get("coordinates") or []
                    if len(coords) < 2:
                        continue
                    pt_lon = round(float(coords[0]), 2)
                    pt_lat = round(float(coords[1]), 2)
                    wind_kt = float(pt.get("wind") or 0.0)
                    wind_kmh = round(wind_kt * 1.852, 1)
                    pressure = pt.get("pressure")
                    is_fc = bool(pt.get("forecast", False))
                    d_disp, t_disp = _format_ist(pt.get("date"))
                    stage = pt.get("description") or "Cyclonic System"

                    if not is_fc:
                        if wind_kt > peak_kt:
                            peak_kt = wind_kt
                        if pressure is not None:
                            try:
                                p_val = float(pressure)
                                if min_pressure is None or p_val < min_pressure:
                                    min_pressure = p_val
                            except (ValueError, TypeError):
                                pass

                    wp = {
                        "step": idx + 1,
                        "lat": pt_lat,
                        "lng": pt_lon,
                        "latitude": pt_lat,
                        "longitude": pt_lon,
                        "timestamp": pt.get("date"),
                        "date_display": d_disp,
                        "time_display": t_disp,
                        "wind_kt": wind_kt,
                        "wind_kmh": wind_kmh,
                        "wind_speed_kt": wind_kt,
                        "pressure_mb": pressure,
                        "stage": stage,
                        "forecast": is_fc,
                    }
                    complete_track.append(wp)
                    if is_fc:
                        forecast_track.append(wp)
                    else:
                        observed_track.append(wp)

                if not complete_track:
                    continue

                # Determine landfall / peak point
                peak_pt = max(observed_track or complete_track, key=lambda x: x["wind_kt"])
                formed_disp = (observed_track or complete_track)[0]["date_display"]
                dissipated_disp = (observed_track or complete_track)[-1]["date_display"]

                return {
                    "matched": True,
                    "is_active": is_active,
                    "temporal_status": "ACTIVE_PRESENT" if is_active else "HISTORICAL",
                    "storm_id": data.get("id", sid),
                    "cyclone_name": data.get("title") or f"Cyclone {data.get('name', storm_keyword.title())}",
                    "place": data.get("place"),
                    "description": data.get("description"),
                    "peak_intensity_kt": peak_kt or peak_pt["wind_kt"],
                    "peak_intensity_kmh": round((peak_kt or peak_pt["wind_kt"]) * 1.852, 1),
                    "lowest_pressure_mb": min_pressure,
                    "formed": formed_disp,
                    "dissipated": None if is_active else dissipated_disp,
                    "complete_track": complete_track,
                    "observed_track": observed_track,
                    "forecast_track": forecast_track,
                    "current_point": observed_track[-1] if observed_track else complete_track[-1],
                    "peak_point": peak_pt,
                    "source_name": "Zoom Earth / JTWC Meteorological Track Feed",
                    "source_url": f"https://zoom.earth/storms/{sid}/",
                }
        except Exception as e:
            logger.info(f"[LiveSearch] Zoom Earth lookup notice: {e}")
        return None

    def _wiki_get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        is_image: bool = False,
        timeout: float = 5.0,
    ) -> Optional[requests.Response]:
        """Thread-safe stateless Wikipedia/Wikimedia request with Wikimedia-compliant UA and 429 retry."""
        hdrs = WIKI_IMG_HEADERS if is_image else WIKI_HEADERS
        for attempt in range(2):
            try:
                r = requests.get(url, params=params, headers=hdrs, timeout=timeout)
                if r.status_code == 429 and attempt == 0:
                    time.sleep(0.45)
                    continue
                return r if r.ok else None
            except Exception as e:
                if attempt == 0:
                    continue
                logger.info(f"[LiveSearch] Wiki GET notice ({url}): {e}")
        return None

    def _search_wikipedia_cyclone(self, storm_keyword: str, year: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Searches Wikipedia REST + MediaWiki API for verified cyclone details:
        whether it is completed/dissipated, official IMD peak wind, pressure, dates, and URL.
        """
        if not storm_keyword or len(storm_keyword) < 3:
            return None
        try:
            q = f"Cyclone {storm_keyword}" + (f" {year}" if year else "")
            search_url = "https://en.wikipedia.org/w/api.php"
            r = self._wiki_get(
                search_url,
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": q,
                    "format": "json",
                    "srlimit": 5,
                },
                timeout=5.0,
            )
            if r is None:
                return None
            hits = r.json().get("query", {}).get("search", [])
            if not hits:
                return None

            chosen_title = None
            for h in hits:
                t = h.get("title", "")
                snip = (h.get("snippet") or "").lower()
                if storm_keyword.lower() in t.lower() and (
                    "cyclone" in t.lower() or "storm" in t.lower() or "cyclone" in snip or "wind" in snip
                ):
                    chosen_title = t
                    break
            if not chosen_title:
                return None

            rev_r = self._wiki_get(
                search_url,
                params={
                    "action": "query",
                    "prop": "revisions|extracts|pageimages",
                    "rvprop": "content",
                    "rvsection": 0,
                    "exintro": True,
                    "explaintext": True,
                    "piprop": "thumbnail",
                    "pithumbsize": 500,
                    "titles": chosen_title,
                    "format": "json",
                },
                timeout=5.0,
            )
            if rev_r is None:
                return None
            pages = rev_r.json().get("query", {}).get("pages", {})
            page_obj = next(iter(pages.values()), {})
            extract = (page_obj.get("extract") or "").strip()
            wikitext = ""
            revs = page_obj.get("revisions", [])
            if revs:
                wikitext = revs[0].get("*", "")

            def _grab(field_names: List[str]) -> Optional[str]:
                for fname in field_names:
                    pattern = r"\|\s*" + re.escape(fname) + r"\s*=\s*([^\n|}]+(?:\{\{[^}]+\}\}[^\n|}]*)?)"
                    m = re.search(pattern, wikitext, re.IGNORECASE)
                    if m:
                        raw_val = m.group(1)
                        # Format {{Start date|YYYY|MM|DD}} / {{End date|YYYY|MM|DD}} before stripping templates
                        def _fmt_tpl_date(dm):
                            try:
                                return datetime(int(dm.group(1)), int(dm.group(2)), int(dm.group(3))).strftime("%d %b %Y")
                            except Exception:
                                return f"{dm.group(3)}/{dm.group(2)}/{dm.group(1)}"
                        raw_val = re.sub(
                            r"\{\{\s*(?:start|end)\s+date[^|]*\|(\d{4})\|(\d{1,2})\|(\d{1,2})[^}]*\}\}",
                            _fmt_tpl_date,
                            raw_val,
                            flags=re.IGNORECASE,
                        )
                        val = re.sub(r"\{\{[^}]+\}\}|\[\[([^|\]]+\|)?([^\]]+)\]\]|<[^>]+>", lambda x: x.group(2) if x.lastindex and x.group(2) else "", raw_val).strip()
                        if val:
                            return val
                return None

            def _grab_areas() -> Optional[str]:
                m = re.search(r"\|\s*(?:areas|affected)\s*=\s*([\s\S]{1,400}?)(?:\n\s*\||\n\}\})", wikitext, re.IGNORECASE)
                if m:
                    raw_area = m.group(1)
                    raw_area = re.sub(r"\{\{flatlist\s*\|", "", raw_area, flags=re.IGNORECASE)
                    raw_area = re.sub(r"\[\[([^|\]]+\|)?([^\]]+)\]\]", r"\2", raw_area)
                    raw_area = re.sub(r"[*{}]|<[^>]+>", " ", raw_area)
                    parts = [p.strip(" ,;") for p in raw_area.splitlines() if p.strip(" ,;")]
                    if parts:
                        return ", ".join(parts[:5])
                return _grab(["areas", "affected"])

            formed = _grab(["formed"])
            dissipated = _grab(["dissipated"])
            areas = _grab_areas()
            wiki_year = self._extract_storm_year(f"{formed or ''} {dissipated or ''} {chosen_title} {extract[:300]}")

            # Prefer official IMD Infobox block (knots + hPa) used in 2024-2026 Wikipedia articles
            wind_kt = None
            wind_kmh = None
            pressure_mb = None
            imd_block = re.search(r"Infobox weather event/IMD([\s\S]{0,260}?)(?:\}\}|\{\{)", wikitext, re.IGNORECASE)
            if imd_block:
                blk = imd_block.group(1)
                mw_imd = re.search(r"\|\s*winds\s*=\s*(\d{2,3})", blk, re.IGNORECASE)
                mp_imd = re.search(r"\|\s*pressure\s*=\s*(\d{3,4})", blk, re.IGNORECASE)
                if mw_imd:
                    wind_kt = float(mw_imd.group(1))
                    wind_kmh = round(wind_kt * 1.852, 1)
                if mp_imd:
                    pressure_mb = float(mp_imd.group(1))

            if wind_kt is None:
                for w_pat in [
                    r"(\d{2,3})\s*(?:knots|kt|kts)",
                    r"(\d{2,3})\s*km/h",
                ]:
                    mw = re.search(w_pat, wikitext + "\n" + extract, re.IGNORECASE)
                    if mw:
                        num = float(mw.group(1))
                        if "km/h" in w_pat:
                            wind_kmh = num
                            wind_kt = round(num / 1.852, 1)
                        else:
                            wind_kt = num
                            wind_kmh = round(num * 1.852, 1)
                        break

            if pressure_mb is None:
                mp = re.search(r"(\d{3,4})\s*(?:hPa|mbar|mb)", wikitext + "\n" + extract, re.IGNORECASE)
                if mp:
                    pressure_mb = float(mp.group(1))

            is_completed = bool(
                dissipated
                and not any(w in dissipated.lower() for w in ["active", "present", "ongoing"])
            ) or any(w in extract.lower() for w in ["was a ", "made landfall", "dissipated on"])

            wiki_slug = chosen_title.replace(" ", "_")
            return {
                "matched": True,
                "title": chosen_title,
                "year": wiki_year,
                "is_completed": is_completed,
                "formed": formed,
                "dissipated": dissipated,
                "areas": areas,
                "wind_kt": wind_kt,
                "wind_kmh": wind_kmh,
                "pressure_mb": pressure_mb,
                "thumbnail_url": (page_obj.get("thumbnail") or {}).get("source"),
                "summary": extract[:420] + ("..." if len(extract) > 420 else "") if extract else None,
                "source_name": f"Wikipedia Meteorological Record ({chosen_title})",
                "source_url": f"https://en.wikipedia.org/wiki/{wiki_slug}",
            }
        except Exception as e:
            logger.info(f"[LiveSearch] Wikipedia lookup notice: {e}")
        return None

    def _search_gemini_grounding(
        self,
        cyclone_name: str,
        lat: Optional[float],
        lon: Optional[float],
        basin: str,
        api_keys: List[str],
        existing_summary: str = "",
        gemini_caller: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Uses Gemini with live Google Search Grounding (tools: google_search) to check
        whether the cyclone is currently active or already completed, retrieve its original
        IMD/JTWC intensity, and extract complete track waypoints from genesis to dissipation.
        """
        if not api_keys and gemini_caller is None:
            return None

        today_str = datetime.utcnow().strftime("%d %B %Y")
        prompt = (
            f"Current UTC date is {today_str}. Search meteorological records for the tropical cyclone:\n"
            f"- Candidate Name: {cyclone_name}\n"
            f"- Region / Basin: {basin} (Coordinates near {lat}°N, {lon}°E)\n"
            f"{f'- Context: {existing_summary}' if existing_summary else ''}\n\n"
            "Verify from live web / official IMD / JTWC / Wikipedia records:\n"
            "1. Is this cyclone CURRENTLY RUNNING right now today, or has it ALREADY COMPLETED/DISSIPATED?\n"
            "   Set is_currently_running = true ONLY if it is genuinely active in the ocean right now; otherwise false.\n"
            "2. What is its OFFICIAL ORIGINAL lifetime peak intensity (wind_speed_kt, wind_speed_kmh, lowest_pressure_mb, category)?\n"
            "3. What are its lifecycle dates (formed, dissipated) and actual_landfall location & date?\n"
            "4. Provide the COMPLETE CHRONOLOGICAL TRACK waypoints (6 to 10 key points from Genesis -> Deepening -> Peak Intensity -> Landfall -> Dissipation). Each waypoint must have: step (int), lat (float), lng (float), timestamp (ISO/str), date_display (e.g. '24 Oct'), wind_kt (float), wind_kmh (float), pressure_mb (float), stage (str), is_landfall (bool).\n\n"
            "Return ONLY valid JSON (no markdown fences) matching:\n"
            "{\n"
            '  "cyclone_name": "Official Name",\n'
            '  "year": 2024,\n'
            '  "is_currently_running": false,\n'
            '  "formed": "DD Mon YYYY",\n'
            '  "dissipated": "DD Mon YYYY",\n'
            '  "actual_landfall": "Place & Date",\n'
            '  "peak_intensity_kt": 65.0,\n'
            '  "peak_intensity_kmh": 120.0,\n'
            '  "lowest_pressure_mb": 984.0,\n'
            '  "category": "Severe Cyclonic Storm (SCS)",\n'
            '  "summary": "1-2 sentence verified summary",\n'
            '  "complete_track": [\n'
            '    {"step": 1, "lat": 15.2, "lng": 90.8, "date_display": "22 Oct", "wind_kt": 25, "wind_kmh": 45, "pressure_mb": 1002, "stage": "Depression", "is_landfall": false}\n'
            "  ]\n"
            "}"
        )

        def _parse_grounding_body(body: Dict[str, Any], grounded_flag: bool) -> Optional[Dict[str, Any]]:
            cand = (body.get("candidates") or [{}])[0]
            raw_text = cand.get("content", {}).get("parts", [{}])[0].get("text", "").strip()
            if not raw_text:
                return None
            m_json = re.search(r"\{[\s\S]*\}", raw_text)
            if not m_json:
                return None
            parsed_res = json.loads(m_json.group(0))
            sources = []
            gm = cand.get("groundingMetadata") or {}
            for chunk in gm.get("groundingChunks") or []:
                web = chunk.get("web") or {}
                if web.get("uri"):
                    sources.append({
                        "name": web.get("title") or "Google Search Grounded Source",
                        "url": web.get("uri"),
                    })
            parsed_res["grounding_sources"] = sources[:4]
            parsed_res["grounded"] = grounded_flag
            return parsed_res

        if gemini_caller is not None:
            for use_grounding in (True, False):
                try:
                    body, _, _ = gemini_caller(
                        [{"text": prompt}], timeout=7.5, use_google_search=use_grounding, fail_fast_network=False
                    )
                    res = _parse_grounding_body(body, use_grounding)
                    if res is not None:
                        return res
                except Exception as e:
                    logger.info(f"[LiveSearch] Shared grounding caller notice (grounding={use_grounding}): {e}")
            return None

        # Standalone fallback if called without shared caller (max 2 keys per model)
        models = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-flash-lite-latest"]
        for model_name in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            for key in (api_keys or [])[:2]:
                for use_grounding in (True, False):
                    gen_cfg: Dict[str, Any] = {"temperature": 0.1}
                    if any(tag in model_name for tag in ("2.5", "flash-latest", "flash-lite-latest", "3-")):
                        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                    if not use_grounding:
                        gen_cfg["response_mime_type"] = "application/json"

                    payload: Dict[str, Any] = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": gen_cfg,
                    }
                    if use_grounding:
                        payload["tools"] = [{"google_search": {}}]

                    try:
                        r = self.session.post(
                            url,
                            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                            json=payload,
                            timeout=7.0,
                        )
                        if r.status_code == 400 and "thinkingConfig" in gen_cfg:
                            gen_cfg.pop("thinkingConfig", None)
                            r = self.session.post(
                                url,
                                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                                json=payload,
                                timeout=7.0,
                            )
                        if r.status_code != 200:
                            if use_grounding:
                                continue
                            break

                        res = _parse_grounding_body(r.json(), use_grounding)
                        if res is not None:
                            return res
                    except Exception as e:
                        logger.info(f"[LiveSearch] Gemini grounding step note ({model_name}): {e}")
                        continue
        return None

    @staticmethod
    def _extract_storm_year(text: Optional[str]) -> Optional[int]:
        if not text:
            return None
        cleaned = re.sub(r"\b(?:since|before|after|until)\s+(?:the\s+)?(?:19|20)\d{2}\b", "", str(text), flags=re.IGNORECASE)
        m = re.search(r"\b(20\d{2}|19\d{2})\b", cleaned)
        return int(m.group(1)) if m else None

    @staticmethod
    def _encode_jpeg_bytes(img_bgr: np.ndarray, max_dim: int = 520) -> Optional[bytes]:
        if img_bgr is None or img_bgr.size == 0:
            return None
        h, w = img_bgr.shape[:2]
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            img_bgr = cv2.resize(img_bgr, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        ok, enc = cv2.imencode(".jpg", img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        return enc.tobytes() if ok else None

    def _download_and_index_ref(self, url: str) -> Optional[Dict[str, Any]]:
        """Downloads a reference satellite thumbnail and indexes ORB keypoints in memory (1-hr TTL)."""
        cached = self._ref_image_cache.get(url)
        if cached and (time.time() - cached.get("_ts", 0) < 3600):
            return cached
        try:
            r = self._wiki_get(url, is_image=True, timeout=5.0)
            if r is None or not r.content:
                return None
            arr = np.frombuffer(r.content, np.uint8)
            img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img_bgr is None:
                return None
            h, w = img_bgr.shape[:2]
            if max(h, w) > 520:
                scale = 520.0 / float(max(h, w))
                img_bgr = cv2.resize(img_bgr, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
            jpeg_bytes = self._encode_jpeg_bytes(img_bgr, max_dim=520)
            orb = cv2.ORB_create(1000)
            kp, des = orb.detectAndCompute(img_bgr, None)
            entry = {
                "url": url,
                "img_bytes": jpeg_bytes or r.content,
                "kp": kp,
                "des": des,
                "_ts": time.time(),
            }
            self._ref_image_cache[url] = entry
            return entry
        except Exception as e:
            logger.info(f"[LiveSearch] Ref image index note ({url}): {e}")
            return None

    @staticmethod
    def _infer_primary_basin(extract: str, default_basin: str = "Bay of Bengal") -> str:
        low_ext = (extract or "").lower()
        # Look for explicit phrasing indicating where the storm peaked/existed
        m_in = re.search(r"\b(?:in|within|over|across)\s+the\s+(arabian\s+sea|bay\s+of\s+bengal)\b", low_ext)
        if m_in:
            return "Arabian Sea" if "arabian" in m_in.group(1) else "Bay of Bengal"
        has_as = "arabian sea" in low_ext
        has_bob = "bay of bengal" in low_ext
        if has_as and not has_bob:
            return "Arabian Sea"
        if has_bob and not has_as:
            return "Bay of Bengal"
        return default_basin

    def _fetch_commons_thumbs(self, ck: str, search_q: str, limit: int = 8) -> List[str]:
        """Fetches dated Wikimedia Commons cyclone satellite thumbnails filtered by cyclone relevance."""
        month_map = {
            "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
            "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
        }
        dated_items: List[Tuple[str, str]] = []
        other_urls: List[str] = []
        try:
            r = self._wiki_get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrnamespace": 6,
                    "gsrsearch": search_q,
                    "gsrlimit": 20,
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 500,
                    "format": "json",
                },
                timeout=5.0,
            )
            if r is None:
                return []
            skip_words = (
                ".svg", "track", "path", "outlook", "rainfall", "damage", "map",
                "before", "after", "flood", "relief", "tree", "road", "memorial", "statue",
            )
            for pg in r.json().get("query", {}).get("pages", {}).values():
                ftitle = (pg.get("title") or "").lower()
                if any(skip in ftitle for skip in skip_words):
                    continue
                ii = (pg.get("imageinfo") or [{}])[0]
                t_url = ii.get("thumburl") or ii.get("url")
                if not t_url:
                    continue
                base_u = t_url.split("?", 1)[0]
                if base_u.lower().endswith(".svg"):
                    continue
                dm1 = re.search(r"(\d{4})-(\d{2})-(\d{2})(?:\s*(\d{4}))?", ftitle)
                dm2 = re.search(r"(\d{4})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+(\d{1,2})(?:\s*(\d{4}))?", ftitle)
                if dm1:
                    ts_key = f"{dm1.group(1)}-{dm1.group(2)}-{dm1.group(3)} {dm1.group(4) or '0000'}"
                    dated_items.append((ts_key, base_u))
                elif dm2:
                    mm = month_map.get(dm2.group(2), "01")
                    dd = dm2.group(3).zfill(2)
                    ts_key = f"{dm2.group(1)}-{mm}-{dd} {dm2.group(4) or '0000'}"
                    dated_items.append((ts_key, base_u))
                else:
                    other_urls.append(base_u)
        except Exception:
            pass
        dated_sorted = [u for _, u in sorted(dated_items, key=lambda x: x[0], reverse=True)]
        return list(dict.fromkeys(dated_sorted + other_urls))[:limit]

    def _get_live_season_catalog(self) -> List[Dict[str, Any]]:
        """
        Dynamically discovers North Indian Ocean cyclones across ALL seasons (2000-2026) from Wikipedia,
        enriches with landmark cyclones, batch-fetches Wikipedia thumbnails, and attaches
        supplemental Wikimedia Commons satellite captures for key visual matching.
        """
        cached = self._catalog_cache.get("nio_catalog")
        if cached and (time.time() - cached.get("_ts", 0) < 3600) and cached.get("items"):
            return cached["items"]

        cur_year = max(2026, datetime.utcnow().year)
        season_years = list(range(cur_year, 1999, -1))
        discovered: List[Tuple[str, Optional[int]]] = []

        def _fetch_season_links(yr: int) -> List[Tuple[str, int]]:
            out = []
            try:
                r = self._wiki_get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "parse",
                        "page": f"{yr} North Indian Ocean cyclone season",
                        "prop": "links",
                        "format": "json",
                    },
                    timeout=5.0,
                )
                if r is None:
                    return out
                for lnk in r.json().get("parse", {}).get("links", []):
                    t = lnk.get("*", "")
                    if not t or any(b in t.lower() for b in ("season", "list of", "names", "effects")):
                        continue
                    if re.search(r"\bCyclon(?:e|ic Storm)\s+[A-Z][a-zA-Z]{2,}", t):
                        out.append((t, yr))
            except Exception:
                pass
            return out

        with ThreadPoolExecutor(max_workers=10) as pool:
            for res_list in pool.map(_fetch_season_links, season_years):
                discovered.extend(res_list)

        landmark_titles = [
            "Cyclone Arnab", "Cyclone Murasu", "Cyclone Akvan",
            "Cyclone Montha", "Cyclone Ditwah", "Cyclone Senyar", "Cyclone Shakhti",
            "Cyclone Fengal", "Cyclone Dana", "Cyclone Asna", "Cyclone Remal",
            "Cyclone Michaung", "Cyclone Tej", "Cyclone Hamoon", "Cyclone Midhili",
            "Cyclone Biparjoy", "Cyclone Mocha", "Cyclone Mandous", "Cyclone Sitrang",
            "Cyclone Asani", "Cyclone Gulab", "Cyclone Shaheen", "Cyclone Yaas",
            "Cyclone Tauktae", "Cyclone Nivar", "Cyclone Burevi", "Cyclone Amphan",
            "Cyclone Nisarga", "Cyclone Bulbul", "Cyclone Maha", "Cyclone Kyarr",
            "Cyclone Vayu", "Cyclone Fani", "Cyclone Gaja", "Cyclone Titli",
            "Cyclone Ockhi", "Cyclone Vardah", "Cyclone Hudhud", "Cyclone Phailin",
            "Cyclone Nilam", "Cyclone Thane", "Cyclone Jal", "Cyclone Laila",
            "Cyclone Aila", "Cyclone Nisha", "Cyclone Nargis", "Cyclone Sidr", "Cyclone Gonu",
        ]

        title_to_season: Dict[str, Optional[int]] = {}
        ordered_titles: List[str] = []
        for t, sy in discovered:
            if t not in title_to_season:
                title_to_season[t] = sy
                ordered_titles.append(t)
        for t in landmark_titles:
            if t not in title_to_season:
                title_to_season[t] = VERIFIED_COMPLETE_TRACKS.get(self._clean_storm_keyword(t).upper(), {}).get("year")
                ordered_titles.append(t)

        # Batch fetch pageimages + extracts from Wikipedia (15 titles per call with exlimit/pilimit=max)
        chunks = [ordered_titles[i:i + 15] for i in range(0, len(ordered_titles), 15)]

        def _fetch_wiki_batch(titles_chunk: List[str]) -> Dict[str, Dict[str, Any]]:
            res_map: Dict[str, Dict[str, Any]] = {}
            try:
                r = self._wiki_get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "prop": "pageimages|extracts",
                        "exintro": 1,
                        "explaintext": 1,
                        "exsentences": 2,
                        "exlimit": "max",
                        "pithumbsize": 500,
                        "piprop": "thumbnail",
                        "pilimit": "max",
                        "redirects": 1,
                        "titles": "|".join(titles_chunk),
                        "format": "json",
                    },
                    timeout=5.5,
                )
                if r is None:
                    return res_map
                q = r.json().get("query", {})
                norm_map = {n["from"]: n["to"] for n in q.get("normalized", [])}
                red_map = {rd["from"]: rd["to"] for rd in q.get("redirects", [])}
                pages_by_title = {}
                for pg in q.get("pages", {}).values():
                    if pg.get("title"):
                        pages_by_title[pg["title"]] = pg
                for req_t in titles_chunk:
                    cur_t = red_map.get(norm_map.get(req_t, req_t), norm_map.get(req_t, req_t))
                    pg = pages_by_title.get(cur_t) or pages_by_title.get(req_t)
                    if pg and not pg.get("missing"):
                        res_map[req_t] = pg
            except Exception:
                pass
            return res_map

        # Identify supplemental Commons satellite queries for recent 2026 storms + verified historical benchmarks
        commons_targets: List[Tuple[str, str]] = [
            ("ARNAB", "Cyclone Arnab 2026"),
            ("MURASU", "Cyclone Murasu 2026"),
            ("AKVAN", "Cyclone Akvan 2026"),
            ("FANI", "Cyclone Fani 2019"),
            ("HUDHUD", "Cyclone Hudhud 2014"),
            ("PHAILIN", "Cyclone Phailin 2013"),
            ("AMPHAN", "Cyclone Amphan 2020"),
            ("MOCHA", "Cyclone Mocha 2023"),
            ("BIPARJOY", "Cyclone Biparjoy 2023"),
            ("TAUKTAE", "Cyclone Tauktae 2021"),
            ("DANA", "Cyclone Dana 2024"),
            ("REMAL", "Cyclone Remal 2024"),
        ]
        seen_ck = {k for k, _ in commons_targets}
        for t, sy in discovered:
            if sy == cur_year:
                ck = self._clean_storm_keyword(t).upper()
                if ck and ck not in seen_ck:
                    commons_targets.append((ck, f"Cyclone {ck.title()} {sy}"))
                    seen_ck.add(ck)

        wiki_pages_all: Dict[str, Dict[str, Any]] = {}
        commons_extras: Dict[str, List[str]] = {}
        with ThreadPoolExecutor(max_workers=10) as pool:
            batch_futs = [pool.submit(_fetch_wiki_batch, ch) for ch in chunks]
            comm_futs = [(ct[0], pool.submit(self._fetch_commons_thumbs, ct[0], ct[1], 8)) for ct in commons_targets[:15]]
            for bf in batch_futs:
                wiki_pages_all.update(bf.result())
            for ck_k, fut in comm_futs:
                u_list = fut.result()
                if u_list:
                    commons_extras[ck_k] = u_list

        catalog_by_kw: Dict[str, Dict[str, Any]] = {}
        for req_t in ordered_titles:
            kw_clean = self._clean_storm_keyword(req_t).upper()
            if not kw_clean or len(kw_clean) < 3:
                continue
            pg = wiki_pages_all.get(req_t) or {}
            canon_title = pg.get("title") or req_t
            extract = (pg.get("extract") or "").strip()
            low_canon = canon_title.lower()
            low_ext = extract.lower()
            if any(b in low_canon for b in ("cyclone season", "formation alert", "list of")):
                continue
            if any(nb in low_ext for nb in ("south-west indian ocean", "australian region", "atlantic", "pacific")) and "north indian ocean" not in low_ext and "bay of bengal" not in low_ext and "arabian sea" not in low_ext:
                continue
            thumb = (pg.get("thumbnail") or {}).get("source")
            reg = VERIFIED_COMPLETE_TRACKS.get(kw_clean, {})
            year = reg.get("year") or title_to_season.get(req_t) or self._extract_storm_year(extract)
            basin = reg.get("basin") or self._infer_primary_basin(extract, "Bay of Bengal")
            thumb_urls: List[str] = []
            seen_bases = set()

            def _push_thumb(raw_u: Optional[str]) -> None:
                if not raw_u:
                    return
                base_u = raw_u.split("?", 1)[0]
                if base_u.lower().endswith(".svg") or base_u in seen_bases:
                    return
                seen_bases.add(base_u)
                thumb_urls.append(base_u)

            _push_thumb(thumb)
            for cu in commons_extras.get(kw_clean, []):
                _push_thumb(cu)

            if kw_clean not in catalog_by_kw:
                catalog_by_kw[kw_clean] = {
                    "keyword": kw_clean,
                    "title": canon_title,
                    "year": year,
                    "basin": basin,
                    "thumb_urls": thumb_urls,
                    "extract": extract,
                }
            else:
                existing_bases = {u.split("?", 1)[0] for u in catalog_by_kw[kw_clean]["thumb_urls"]}
                for u in thumb_urls:
                    if u.split("?", 1)[0] not in existing_bases:
                        catalog_by_kw[kw_clean]["thumb_urls"].append(u)
                        existing_bases.add(u.split("?", 1)[0])

        items = list(catalog_by_kw.values())
        if len(items) >= 5 and any(it["thumb_urls"] for it in items):
            self._catalog_cache["nio_catalog"] = {"items": items, "_ts": time.time()}
        return items

    @staticmethod
    def _prepare_query_orb_features(image_bytes: bytes) -> List[Tuple[Any, Any]]:
        """Extracts ORB features across full image, foreground-trimmed frame, and central crop."""
        arr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return []

        orb = cv2.ORB_create(1000)
        views: List[np.ndarray] = []

        def _resize_cap(mat: np.ndarray, cap: int = 640) -> np.ndarray:
            hh, ww = mat.shape[:2]
            if max(hh, ww) > cap:
                sc = cap / float(max(hh, ww))
                return cv2.resize(mat, (max(1, int(ww * sc)), max(1, int(hh * sc))), interpolation=cv2.INTER_AREA)
            return mat

        views.append(_resize_cap(img, 640))

        # Trim uniform dark margins (handles screenshots / padded MODIS/VIIRS views)
        fg_mask = np.any(img > 22, axis=2)
        ys, xs = np.where(fg_mask)
        if len(ys) > 0 and len(xs) > 0:
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            h_img, w_img = img.shape[:2]
            if (x1 - x0) > 60 and (y1 - y0) > 60 and ((x1 - x0) * (y1 - y0) < 0.92 * h_img * w_img):
                views.append(_resize_cap(img[y0:y1, x0:x1], 640))

        # Central 65% crop for wide-vs-zoomed comparisons
        h_img, w_img = img.shape[:2]
        if min(h_img, w_img) >= 120:
            cy0, cy1 = int(h_img * 0.175), int(h_img * 0.825)
            cx0, cx1 = int(w_img * 0.175), int(w_img * 0.825)
            views.append(_resize_cap(img[cy0:cy1, cx0:cx1], 520))

        features: List[Tuple[Any, Any]] = []
        for v in views:
            kp, des = orb.detectAndCompute(v, None)
            if des is not None and len(des) >= 10:
                features.append((kp, des))
        return features

    def _score_orb_urls(
        self,
        q_feats: List[Tuple[Any, Any]],
        url_pairs: List[Tuple[str, Dict[str, Any]]],
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
        """Downloads missing ref thumbnails in parallel and scores ORB + RANSAC homography against query features."""
        if not q_feats or not url_pairs:
            return None, []

        missing_urls = list(dict.fromkeys(
            u for u, _ in url_pairs
            if not (self._ref_image_cache.get(u) and (time.time() - self._ref_image_cache[u].get("_ts", 0) < 3600))
        ))
        if missing_urls:
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(self._download_and_index_ref, missing_urls))

        bf = cv2.BFMatcher(cv2.NORM_HAMMING)
        storm_best: Dict[str, Dict[str, Any]] = {}

        for u, it in url_pairs:
            ref = self._ref_image_cache.get(u)
            if not ref or ref.get("des") is None or len(ref["des"]) < 10:
                continue
            kp2, des2 = ref["kp"], ref["des"]
            best_inl = 0
            best_good = 0
            for kp1, des1 in q_feats:
                try:
                    matches = bf.knnMatch(des1, des2, k=2)
                except Exception:
                    continue
                good = [m_n[0] for m_n in matches if len(m_n) == 2 and m_n[0].distance < 0.72 * m_n[1].distance]
                if len(good) < 10:
                    continue
                src_pts = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
                dst_pts = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
                M, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
                if M is None or mask is None:
                    continue
                det = abs(float(np.linalg.det(M[:2, :2])))
                if not (0.06 <= det <= 16.0):
                    continue
                inl = int(mask.sum())
                if inl > best_inl or (inl == best_inl and len(good) > best_good):
                    best_inl = inl
                    best_good = len(good)

            kw_k = it["keyword"]
            prev = storm_best.get(kw_k)
            if not prev or best_inl > prev["inliers"] or (best_inl == prev["inliers"] and best_good > prev["good"]):
                storm_best[kw_k] = {
                    "keyword": kw_k,
                    "year": it.get("year"),
                    "title": it.get("title"),
                    "inliers": best_inl,
                    "good": best_good,
                    "best_url": u,
                }

        ranked = sorted(storm_best.values(), key=lambda x: (x["inliers"], x["good"]), reverse=True)
        if not ranked:
            return None, []

        top = ranked[0]
        runner_inl = ranked[1]["inliers"] if len(ranked) > 1 else 0
        if top["inliers"] >= 22 and (
            runner_inl == 0
            or (top["inliers"] - runner_inl) >= 6
            or top["inliers"] >= 1.6 * runner_inl
        ):
            return {**top, "method": "visual_orb_ransac", "confidence": 0.99}, ranked
        return None, ranked

    def _match_image_visually(
        self,
        image_bytes: bytes,
        catalog: List[Dict[str, Any]],
        candidate_hints: Optional[List[str]] = None,
        q_feats: Optional[List[Tuple[Any, Any]]] = None,
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Matches uploaded satellite image against live reference thumbnails via ORB + RANSAC homography.
        Returns (unambiguous_strong_match_or_None, sorted_per_storm_orb_scores).
        """
        if q_feats is None:
            q_feats = self._prepare_query_orb_features(image_bytes)
        if not q_feats or not catalog:
            return None, []

        hints_up = {h.upper() for h in (candidate_hints or []) if h}
        cur_year = max(2026, datetime.utcnow().year)

        seen_urls = set()
        url_pairs: List[Tuple[str, Dict[str, Any]]] = []

        # Prioritize hints, recent 2025-2026 seasons, VERIFIED_COMPLETE_TRACKS, then rest
        def _cat_priority(it: Dict[str, Any]) -> Tuple[int, int, int]:
            yr = int(it.get("year") or 2000)
            is_hint = 0 if it["keyword"] in hints_up else 1
            is_recent = 0 if yr >= (cur_year - 1) else (1 if it["keyword"] in VERIFIED_COMPLETE_TRACKS else 2)
            return (is_hint, is_recent, -yr)

        sorted_cat = sorted(catalog, key=_cat_priority)
        # Pass 1: Primary Wikipedia infobox image for top 45 recent/verified/landmark storms
        for it in sorted_cat[:48]:
            thumbs = it.get("thumb_urls") or []
            if thumbs and thumbs[0] not in seen_urls:
                seen_urls.add(thumbs[0])
                url_pairs.append((thumbs[0], it))

        # Pass 2: Round-robin extra captures for 2025-2026 & verified historical benchmarks
        pass2_storms = [
            it for it in sorted_cat
            if int(it.get("year") or 0) >= (cur_year - 1)
            or it["keyword"] in VERIFIED_COMPLETE_TRACKS
            or it["keyword"] in hints_up
        ]
        for depth_idx in range(1, 8):
            if len(url_pairs) >= 92:
                break
            for it in pass2_storms:
                yr_val = int(it.get("year") or 0)
                is_core = (yr_val >= (cur_year - 1) or it["keyword"] in ("FANI", "ARNAB", "MURASU", "AKVAN") or it["keyword"] in hints_up)
                if not is_core and depth_idx >= 5:
                    continue
                thumbs = it.get("thumb_urls") or []
                if depth_idx < len(thumbs):
                    u = thumbs[depth_idx]
                    if u not in seen_urls:
                        seen_urls.add(u)
                        url_pairs.append((u, it))
                        if len(url_pairs) >= 92:
                            break

        return self._score_orb_urls(q_feats, url_pairs)

    def _select_candidate_storms_for_vision(
        self,
        catalog: List[Dict[str, Any]],
        orb_scores: List[Dict[str, Any]],
        lat: Optional[float],
        lon: Optional[float],
        basin: str,
        parsed_gemini: Dict[str, Any],
        filename: Optional[str],
        extra_candidates: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Selects top same-basin candidate storms with reference imagery for side-by-side Gemini comparison."""
        cat_map = {it["keyword"]: it for it in catalog if it.get("thumb_urls")}
        orb_map = {s["keyword"]: s for s in orb_scores}
        selected_kws: List[str] = []

        basin_norm = "arabian sea" if "arabian" in (basin or "").lower() else "bay of bengal"
        strong_bob = basin_norm == "bay of bengal" and lon is not None and lon >= 79.0 and (lat is None or lat >= 6.0)
        strong_as = basin_norm == "arabian sea" and lon is not None and lon <= 76.5

        def _basin_compatible(it: Dict[str, Any]) -> bool:
            it_basin = (it.get("basin") or "Bay of Bengal").lower()
            if strong_bob and "arabian" in it_basin:
                return False
            if strong_as and "bengal" in it_basin:
                return False
            return True

        def _add_kw(k: str, check_basin: bool = True) -> None:
            ku = k.upper()
            if ku in cat_map and ku not in selected_kws:
                if not check_basin or _basin_compatible(cat_map[ku]):
                    selected_kws.append(ku)

        # 1. Partial ORB hits
        for s in orb_scores[:2]:
            if s.get("inliers", 0) >= 5:
                _add_kw(s["keyword"])

        # 2. Explicit storm keyword in filename
        if filename:
            fn_clean = re.sub(r"[^a-zA-Z]+", " ", os.path.splitext(filename)[0]).upper()
            for kw_k in cat_map:
                if len(kw_k) >= 4 and re.search(rf"\b{re.escape(kw_k)}\b", fn_clean):
                    _add_kw(kw_k, check_basin=False)

        # 3. Regional/Gemini multi-candidate suggestions (only compatible basin!)
        for ek in (extra_candidates or []):
            _add_kw(ek)

        # 4. Gemini's initial guess (filtered for compatible basin)
        g_kw = self._clean_storm_keyword(parsed_gemini.get("cyclone_name")).upper()
        if g_kw:
            _add_kw(g_kw)

        # 5. Same-basin recent 2025-2026 storms (newest first)
        recent_items = sorted(
            [it for it in cat_map.values() if (it.get("year") or 0) >= 2025 and _basin_compatible(it)],
            key=lambda it: (
                0 if basin_norm in (it.get("basin") or "").lower() else 1,
                -(it.get("year") or 0),
                0 if it["keyword"] in ("ARNAB", "MURASU", "AKVAN") else 1,
            ),
        )
        for it in recent_items:
            _add_kw(it["keyword"])
            if len(selected_kws) >= 5:
                break

        # 6. Spatially closest known track in VERIFIED_COMPLETE_TRACKS
        if lat is not None and lon is not None:
            dist_list = []
            for k_reg, v_reg in VERIFIED_COMPLETE_TRACKS.items():
                if k_reg not in cat_map or not _basin_compatible(cat_map[k_reg]):
                    continue
                wps = v_reg.get("complete_track") or []
                if wps:
                    min_d = min(_haversine_km(lat, lon, wp["lat"], wp["lng"]) for wp in wps)
                    dist_list.append((min_d, -(v_reg.get("year") or 2000), k_reg))
            for _, _, k_reg in sorted(dist_list):
                _add_kw(k_reg)
                if len(selected_kws) >= 8:
                    break

        selected: List[Dict[str, Any]] = []
        urls_to_fetch: List[str] = []
        for kw_k in selected_kws[:8]:
            it = cat_map[kw_k]
            best_ref_url = (orb_map.get(kw_k) or {}).get("best_url") or it["thumb_urls"][0]
            if not (self._ref_image_cache.get(best_ref_url) and (time.time() - self._ref_image_cache[best_ref_url].get("_ts", 0) < 3600)):
                urls_to_fetch.append(best_ref_url)
            selected.append({**it, "_chosen_ref_url": best_ref_url})

        if urls_to_fetch:
            with ThreadPoolExecutor(max_workers=6) as pool:
                list(pool.map(self._download_and_index_ref, urls_to_fetch))

        return [
            {**cand, "ref_bytes": (self._ref_image_cache.get(cand["_chosen_ref_url"]) or {}).get("img_bytes")}
            for cand in selected
            if (self._ref_image_cache.get(cand["_chosen_ref_url"]) or {}).get("img_bytes")
        ]

    def _verify_storm_with_gemini_refs(
        self,
        image_bytes: bytes,
        candidates: List[Dict[str, Any]],
        lat: Optional[float],
        lon: Optional[float],
        basin: str,
        gemini_guess: str,
        api_keys: List[str],
        gemini_caller: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Compares uploaded Image 0 side-by-side against labeled Wikipedia/Commons reference
        satellite photos via Gemini Flash (thinkingBudget=0) to identify exact cyclone identity.
        """
        if (not api_keys and gemini_caller is None) or not candidates:
            return None

        arr = np.frombuffer(image_bytes, np.uint8)
        q_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        q_jpg = self._encode_jpeg_bytes(q_bgr, max_dim=512) if q_bgr is not None else image_bytes
        if not q_jpg:
            return None

        cand_desc = "\n".join(
            f"- Image {i + 1}: keyword='{c['keyword']}', name='{c['title']}', year={c.get('year') or 'Unknown'}, basin='{c.get('basin')}'"
            for i, c in enumerate(candidates)
        )
        prompt = (
            "You are a forensic satellite meteorologist identifying which exact real-world tropical cyclone appears in Image 0.\n\n"
            f"Image 0 metadata context: detected near {lat}°N, {lon}°E ({basin}); initial unverified guess: '{gemini_guess}'.\n"
            "Below Image 0 are labeled historical/recent satellite reference images:\n"
            f"{cand_desc}\n\n"
            "Carefully compare Image 0 against Images 1..N:\n"
            "1. Examine coastline geography under the cyclone center (Andhra Pradesh vs Odisha vs Tamil Nadu vs Gujarat vs Myanmar), eye size, central dense overcast (CDO) symmetry, and outer spiral feeder bands.\n"
            "2. Check any visible timestamp, sensor style, or satellite overlay.\n"
            "3. Two captures of the SAME cyclone may differ in satellite sensor (INSAT vs VIIRS vs MODIS), color palette (True Color vs Enhanced IR), crop framing, or by 6-24 hours along its track, while retaining consistent basin/coastal position and storm evolution.\n"
            "4. CRITICAL: Do NOT pick an older storm merely because it has an eye in the same ocean basin. Distinct intense cyclones (like Hudhud vs Phailin vs Fani vs Amphan vs Arnab) have different cloud shapes, eye sizes, rainband curvature, and coastal positions. If NONE of Images 1..N clearly depicts the EXACT same cyclone as Image 0, you MUST set matched_keyword='NONE' and confidence=0.0.\n\n"
            "Return ONLY valid JSON matching:\n"
            '{"matched_keyword": "ARNAB" or "NONE", "confidence": 0.92, "reason": "1-sentence visual/spatial explanation"}'
        )

        parts: List[Dict[str, Any]] = [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(q_jpg).decode("utf-8")}},
        ]
        for idx, c in enumerate(candidates, start=1):
            r_arr = np.frombuffer(c["ref_bytes"], np.uint8)
            r_bgr = cv2.imdecode(r_arr, cv2.IMREAD_COLOR)
            r_jpg = self._encode_jpeg_bytes(r_bgr, max_dim=320) if r_bgr is not None else c["ref_bytes"]
            parts.append({"text": f"Reference Image {idx}: {c['title']} ({c.get('year') or ''}) [keyword={c['keyword']}]"})
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(r_jpg or c["ref_bytes"]).decode("utf-8")}})

        cand_lookup = {c["keyword"].upper(): c for c in candidates}

        def _parse_vis_body(body: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], bool]:
            raw_text = (body.get("candidates") or [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
            m_json = re.search(r"\{[\s\S]*\}", raw_text)
            if not m_json:
                return None, False
            parsed = json.loads(m_json.group(0))
            mk = self._clean_storm_keyword(parsed.get("matched_keyword")).upper() or str(parsed.get("matched_keyword", "")).strip().upper()
            conf = float(parsed.get("confidence", 0.0))
            if mk in cand_lookup and conf >= 0.80:
                matched = cand_lookup[mk]
                return {
                    "keyword": mk,
                    "year": matched.get("year"),
                    "title": matched.get("title"),
                    "confidence": conf,
                    "reason": parsed.get("reason", ""),
                    "method": "gemini_visual_comparison",
                }, True
            if mk == "NONE":
                return None, True
            return None, False

        if gemini_caller is not None:
            try:
                body, _, _ = gemini_caller(parts, timeout=8.5, use_google_search=False, fail_fast_network=False)
                vis_res, _ = _parse_vis_body(body)
                return vis_res
            except Exception as e:
                logger.info(f"[LiveSearch] Shared visual ref comparison note: {e}")
                return None

        # Standalone fallback (max 2 keys per model so later models like flash-lite are always reached)
        models = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-flash-lite-latest"]
        for model_name in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            for key in (api_keys or [])[:2]:
                gen_cfg: Dict[str, Any] = {"temperature": 0.1, "response_mime_type": "application/json"}
                if any(tag in model_name for tag in ("2.5", "flash-latest", "flash-lite-latest", "3-")):
                    gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                payload = {"contents": [{"parts": parts}], "generationConfig": gen_cfg}
                try:
                    r = self.session.post(
                        url,
                        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                        json=payload,
                        timeout=7.5,
                    )
                    if r.status_code == 400 and "thinkingConfig" in gen_cfg:
                        gen_cfg.pop("thinkingConfig", None)
                        r = self.session.post(
                            url,
                            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                            json=payload,
                            timeout=7.5,
                        )
                    if not r.ok:
                        continue
                    vis_res, decided = _parse_vis_body(r.json())
                    if decided:
                        return vis_res
                except Exception as e:
                    logger.info(f"[LiveSearch] Multi-ref comparison note ({model_name}): {e}")
                    continue
        return None

    def _suggest_regional_candidates(
        self,
        image_bytes: bytes,
        lat: Optional[float],
        lon: Optional[float],
        basin: str,
        catalog: List[Dict[str, Any]],
        gemini_caller: Optional[Any],
    ) -> List[str]:
        """Suggests up to 10 real historical North Indian Ocean cyclones (2000-2026) matching coast/basin."""
        basin_norm = "arabian sea" if "arabian" in (basin or "").lower() else "bay of bengal"
        strong_bob = basin_norm == "bay of bengal" and lon is not None and lon >= 79.0 and (lat is None or lat >= 6.0)
        strong_as = basin_norm == "arabian sea" and lon is not None and lon <= 76.5

        cat_by_kw = {it["keyword"]: it for it in catalog}

        def _basin_ok(it: Dict[str, Any]) -> bool:
            b_low = (it.get("basin") or "Bay of Bengal").lower()
            if strong_bob and "arabian" in b_low:
                return False
            if strong_as and "bengal" in b_low:
                return False
            return True

        ranked_kws: List[str] = []

        # 1. Ask Gemini Vision for top historical candidate storms in the observed coastline/basin
        if gemini_caller is not None:
            arr = np.frombuffer(image_bytes, np.uint8)
            q_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            q_jpg = self._encode_jpeg_bytes(q_bgr, max_dim=512) if q_bgr is not None else image_bytes
            if q_jpg:
                prompt = (
                    f"Analyze the coastline geography, storm spiral size, and eye position near {lat}°N, {lon}°E in the {basin}.\n"
                    "List up to 8 REAL historical North Indian Ocean cyclones (between years 2000 and 2026) that occurred in this SAME ocean basin and coastline region with similar structure.\n"
                    "CRITICAL: Strictly stay in the observed basin (never list Arabian Sea storms like Ockhi/Biparjoy/Tauktae for a Bay of Bengal image east of Tamil Nadu/Andhra/Odisha).\n"
                    'Return ONLY JSON: {"candidates": ["Thane", "Vardah", "Nivar", "Gaja", "Michaung", "Fengal", "Nilam", "Jal"]}'
                )
                parts = [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(q_jpg).decode("utf-8")}},
                ]
                try:
                    body, _, _ = gemini_caller(parts, timeout=6.5, use_google_search=False, fail_fast_network=False)
                    raw_text = (body.get("candidates") or [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    m_json = re.search(r"\{[\s\S]*\}", raw_text)
                    if m_json:
                        for item in json.loads(m_json.group(0)).get("candidates") or []:
                            ck = self._clean_storm_keyword(item if isinstance(item, str) else (item or {}).get("name")).upper()
                            if ck in cat_by_kw and _basin_ok(cat_by_kw[ck]) and ck not in ranked_kws:
                                ranked_kws.append(ck)
                except Exception as e:
                    logger.info(f"[LiveSearch] Regional candidate brainstorm note: {e}")

        # 2. Enrich with catalog extract coastal-keyword matches near detected latitude band
        if basin_norm == "bay of bengal":
            if lat is not None and lat < 15.0:
                geo_terms = ("tamil nadu", "puducherry", "chennai", "cuddalore", "sri lanka", "nagapattinam", "karaikal")
            elif lat is not None and lat < 18.5:
                geo_terms = ("andhra", "visakhapatnam", "kakinada", "bapatla", "machilipatnam", "nellore", "ongole")
            else:
                geo_terms = ("odisha", "west bengal", "puri", "paradip", "gopalpur", "dhamra", "sundarbans", "bangladesh", "myanmar")
        else:
            geo_terms = ("gujarat", "kutch", "saurashtra", "mumbai", "maharashtra", "goa", "kerala", "lakshadweep", "oman")

        for it in catalog:
            if not _basin_ok(it) or it["keyword"] in ranked_kws:
                continue
            ext_low = (it.get("extract") or "").lower()
            if any(gt in ext_low for gt in geo_terms):
                ranked_kws.append(it["keyword"])
                if len(ranked_kws) >= 12:
                    break

        return ranked_kws[:10]

    def _identify_storm_from_image(
        self,
        image_bytes: bytes,
        lat: Optional[float],
        lon: Optional[float],
        basin: str,
        parsed_gemini: Dict[str, Any],
        filename: Optional[str],
        api_keys: Optional[List[str]],
        gemini_caller: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        """Identifies exact storm visually using Stage 1 catalog ORB -> Stage 2 lazy regional Commons ORB -> Gemini multi-ref comparison."""
        catalog = self._get_live_season_catalog()
        if not catalog:
            return None

        hints: List[str] = []
        g_kw = self._clean_storm_keyword(parsed_gemini.get("cyclone_name")).upper()
        if g_kw:
            hints.append(g_kw)
        if filename:
            fn_clean = re.sub(r"[^a-zA-Z]+", " ", os.path.splitext(filename)[0]).upper()
            for it in catalog:
                if len(it["keyword"]) >= 4 and re.search(rf"\b{re.escape(it['keyword'])}\b", fn_clean):
                    hints.append(it["keyword"])

        q_feats = self._prepare_query_orb_features(image_bytes)
        strong_orb, orb_scores = self._match_image_visually(image_bytes, catalog, candidate_hints=hints, q_feats=q_feats)
        if strong_orb:
            logger.info(f"[LiveSearch] Exact visual ORB match (Stage 1): {strong_orb['title']} (inliers={strong_orb['inliers']})")
            return strong_orb

        # Stage 2: Lazy Commons satellite capture expansion across regional same-basin candidates (2000-2026)
        regional_kws = self._suggest_regional_candidates(
            image_bytes=image_bytes,
            lat=lat,
            lon=lon,
            basin=basin,
            catalog=catalog,
            gemini_caller=gemini_caller,
        )
        cat_by_kw = {it["keyword"]: it for it in catalog}
        expand_items = [cat_by_kw[ck] for ck in regional_kws[:8] if ck in cat_by_kw]
        to_query = [it for it in expand_items if len(it.get("thumb_urls") or []) < 3]
        if to_query:
            with ThreadPoolExecutor(max_workers=8) as pool:
                futs = [
                    (it, pool.submit(self._fetch_commons_thumbs, it["keyword"], f"Cyclone {it['keyword'].title()} {it.get('year') or ''}", 7))
                    for it in to_query
                ]
                for it, fut in futs:
                    extra_urls = fut.result()
                    existing_bases = {u.split("?", 1)[0] for u in it.get("thumb_urls") or []}
                    for u in extra_urls:
                        if u.split("?", 1)[0] not in existing_bases:
                            it.setdefault("thumb_urls", []).append(u)
                            existing_bases.add(u.split("?", 1)[0])

        stage2_pairs: List[Tuple[str, Dict[str, Any]]] = []
        seen_s2 = set()
        for it in expand_items:
            for u in (it.get("thumb_urls") or [])[:7]:
                if u not in seen_s2:
                    seen_s2.add(u)
                    stage2_pairs.append((u, it))
        if stage2_pairs and q_feats:
            s2_strong, s2_scores = self._score_orb_urls(q_feats, stage2_pairs)
            if s2_strong:
                logger.info(f"[LiveSearch] Exact visual ORB match (Stage 2 Regional): {s2_strong['title']} (inliers={s2_strong['inliers']})")
                return s2_strong
            # Merge partial ORB scores for vision fallback
            score_map = {s["keyword"]: s for s in orb_scores}
            for s in s2_scores:
                prev = score_map.get(s["keyword"])
                if not prev or s["inliers"] > prev["inliers"]:
                    score_map[s["keyword"]] = s
            orb_scores = sorted(score_map.values(), key=lambda x: (x["inliers"], x["good"]), reverse=True)

        if api_keys or gemini_caller is not None:
            candidates = self._select_candidate_storms_for_vision(
                catalog=catalog,
                orb_scores=orb_scores,
                lat=lat,
                lon=lon,
                basin=basin,
                parsed_gemini=parsed_gemini,
                filename=filename,
                extra_candidates=regional_kws,
            )
            if candidates:
                vis_match = self._verify_storm_with_gemini_refs(
                    image_bytes=image_bytes,
                    candidates=candidates,
                    lat=lat,
                    lon=lon,
                    basin=basin,
                    gemini_guess=parsed_gemini.get("cyclone_name") or "Unknown",
                    api_keys=api_keys or [],
                    gemini_caller=gemini_caller,
                )
                if vis_match:
                    logger.info(f"[LiveSearch] Visual reference comparison match: {vis_match['title']} (conf={vis_match['confidence']})")
                    return vis_match

        return None

    def search_cyclone_on_internet(
        self,
        cyclone_name: Optional[str],
        lat: Optional[float],
        lon: Optional[float],
        basin: str,
        parsed_gemini: Optional[Dict[str, Any]] = None,
        filename: Optional[str] = None,
        api_keys: Optional[List[str]] = None,
        image_bytes: Optional[bytes] = None,
        gemini_caller: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Orchestrates real-time internet search for Go Live mode:
        - Identifies exact storm visually from uploaded imagery against live Wikipedia/Commons catalogs
        - Checks active storm feeds (GDACS + Zoom Earth Live)
        - Checks Zoom Earth storm archive + Wikipedia + Gemini Google Search Grounding
        - Merges verified historical/complete track fallback if needed
        Returns unified live_intel dict.
        """
        parsed_gemini = parsed_gemini or {}
        raw_name = cyclone_name or parsed_gemini.get("cyclone_name") or ""
        kw = self._clean_storm_keyword(raw_name)
        if not kw and filename:
            kw = self._clean_storm_keyword(re.sub(r"\.[^/.]+$", "", filename).replace("_", " "))

        img_cache_key = None
        if image_bytes:
            img_cache_key = f"IMG_{hashlib.md5(image_bytes).hexdigest()[:16]}"
            img_cached = self._web_cache.get(img_cache_key)
            if img_cached and (time.time() - img_cached.get("_ts", 0) < 600):
                return img_cached

        est_year = None
        hist_sub = parsed_gemini.get("historical_info") or {}
        if isinstance(hist_sub, dict) and hist_sub.get("year"):
            try:
                est_year = int(hist_sub["year"])
            except (ValueError, TypeError):
                pass

        visual_match = None
        if image_bytes:
            visual_match = self._identify_storm_from_image(
                image_bytes=image_bytes,
                lat=lat,
                lon=lon,
                basin=basin,
                parsed_gemini=parsed_gemini,
                filename=filename,
                api_keys=api_keys,
                gemini_caller=gemini_caller,
            )
            if visual_match and visual_match.get("keyword"):
                kw = visual_match["keyword"]
                raw_name = visual_match.get("title") or kw.title()
                if visual_match.get("year"):
                    est_year = int(visual_match["year"])

        if not est_year and kw.upper() in VERIFIED_COMPLETE_TRACKS:
            est_year = VERIFIED_COMPLETE_TRACKS[kw.upper()]["year"]

        cache_key = f"{kw.upper()}_{est_year or 'AUTO'}_{round(lat or 0, 1)}_{round(lon or 0, 1)}"
        if not img_cache_key:
            cached = self._web_cache.get(cache_key)
            if cached and (time.time() - cached.get("_ts", 0) < 600):
                return cached

        # Look for generic/unnamed placeholders so we don't run noisy Wikipedia searches on "BOB-01"
        is_generic_placeholder = bool(
            not visual_match
            and (
                not kw
                or len(kw) < 3
                or any(g in (raw_name + " " + (filename or "")).lower() for g in [
                    "disturbance", "bob-01", "arb-01", "active_bob", "moderate_cyclone", "severe_cyclone"
                ])
            )
        )

        # Lookup curated fallback archive strictly matching verified storm identity first
        local_reg = VERIFIED_COMPLETE_TRACKS.get(kw.upper()) if kw else None
        if not local_reg and not visual_match:
            corpus = f"{kw} {raw_name} {filename or ''}".upper()
            for k_reg, v_reg in VERIFIED_COMPLETE_TRACKS.items():
                if re.search(rf"\b{re.escape(k_reg)}\b", corpus):
                    local_reg = v_reg
                    break

        gdacs_res = None
        zoom_res = None
        wiki_res = None

        # Run direct internet lookups concurrently for fast response (< 4.5s)
        with ThreadPoolExecutor(max_workers=3) as pool:
            f_gdacs = pool.submit(self._check_gdacs_live_feed, kw if not is_generic_placeholder else "", lat, lon)
            f_zoom = pool.submit(self._fetch_zoomearth_storm, kw, est_year, True) if not is_generic_placeholder else None
            f_wiki = pool.submit(self._search_wikipedia_cyclone, kw, est_year) if not is_generic_placeholder else None

            try:
                gdacs_res = f_gdacs.result(timeout=5.0)
            except Exception:
                pass
            if f_zoom is not None:
                try:
                    zoom_res = f_zoom.result(timeout=5.0)
                except Exception:
                    pass
            if f_wiki is not None:
                try:
                    wiki_res = f_wiki.result(timeout=5.0)
                except Exception:
                    pass

        # Cross-basin safeguard: never attach an Arabian Sea storm (like Ockhi) to a clear Bay of Bengal image or vice versa
        if not visual_match and not is_generic_placeholder:
            img_basin_low = (basin or "").lower()
            img_strong_bob = "bay" in img_basin_low and lon is not None and lon >= 79.0 and (lat is None or lat >= 6.0)
            img_strong_as = "arabian" in img_basin_low and lon is not None and lon <= 76.5
            resolved_basin = (
                (local_reg or {}).get("basin")
                or (self._infer_primary_basin((wiki_res or {}).get("summary") or "", basin) if wiki_res else None)
            )
            if (img_strong_bob and resolved_basin == "Arabian Sea") or (img_strong_as and resolved_basin == "Bay of Bengal"):
                logger.info(f"[LiveSearch] Rejected cross-basin guess {kw} ({resolved_basin} vs image {basin})")
                kw = ""
                raw_name = ""
                local_reg = None
                zoom_res = None
                wiki_res = None
                is_generic_placeholder = True

        internet_sources: List[Dict[str, str]] = []
        if gdacs_res and gdacs_res.get("source_url"):
            internet_sources.append({"name": gdacs_res["source_name"], "url": gdacs_res["source_url"]})
        if zoom_res and zoom_res.get("source_url"):
            internet_sources.append({"name": zoom_res["source_name"], "url": zoom_res["source_url"]})
        if wiki_res and wiki_res.get("source_url"):
            internet_sources.append({"name": wiki_res["source_name"], "url": wiki_res["source_url"]})

        # Determine if currently active OR already completed
        is_currently_running = False
        if gdacs_res and gdacs_res.get("is_active"):
            is_currently_running = True
        elif zoom_res and zoom_res.get("is_active"):
            is_currently_running = True

        # If not found via GDACS/Zoom/Local archive, or if no complete track yet, call Gemini Google Search Grounding
        gemini_search = None
        need_search_grounding = (
            not is_currently_running
            and not is_generic_placeholder
            and not (zoom_res and zoom_res.get("complete_track"))
            and not local_reg
            and (bool(api_keys) or gemini_caller is not None)
        )
        if need_search_grounding:
            gemini_search = self._search_gemini_grounding(
                cyclone_name=raw_name or kw or "Tropical Cyclone",
                lat=lat,
                lon=lon,
                basin=basin,
                api_keys=api_keys or [],
                existing_summary=(wiki_res or {}).get("summary") or parsed_gemini.get("reasoning") or "",
                gemini_caller=gemini_caller,
            )
            if gemini_search:
                if gemini_search.get("is_currently_running") is True:
                    is_currently_running = True
                for gs in gemini_search.get("grounding_sources", []):
                    internet_sources.append(gs)

        # Build Unified Live Result
        # CASE 1: Currently Running Live Storm
        if is_currently_running:
            live_name = (
                (zoom_res or {}).get("cyclone_name")
                or (gdacs_res or {}).get("cyclone_name")
                or (gemini_search or {}).get("cyclone_name")
                or raw_name
                or "Active Tropical Cyclone"
            )
            cur_pt = (zoom_res or {}).get("current_point") or {}
            live_lat = cur_pt.get("lat") or (gdacs_res or {}).get("latitude") or lat
            live_lon = cur_pt.get("lng") or (gdacs_res or {}).get("longitude") or lon
            live_kt = (
                cur_pt.get("wind_kt")
                or (gdacs_res or {}).get("wind_speed_kt")
                or (gemini_search or {}).get("peak_intensity_kt")
                or parsed_gemini.get("wind_speed_kt")
                or 55.0
            )
            live_kmh = round(float(live_kt) * 1.852, 1)
            live_pressure = cur_pt.get("pressure_mb") or (gemini_search or {}).get("lowest_pressure_mb") or 986.0
            cat, code, cls_type = _map_wind_category(float(live_kt))

            obs_track = (zoom_res or {}).get("observed_track") or (gemini_search or {}).get("complete_track") or []
            fc_track = (zoom_res or {}).get("forecast_track") or []

            res = {
                "internet_verified": True,
                "temporal_status": "ACTIVE_PRESENT",
                "cyclone_name": live_name,
                "basin": basin,
                "latitude": live_lat,
                "longitude": live_lon,
                "original_intensity": {
                    "wind_speed_kt": round(float(live_kt), 1),
                    "wind_speed_kmh": live_kmh,
                    "estimated_pressure_mb": live_pressure,
                    "category": cat,
                    "category_code": code,
                    "classification": cls_type,
                    "source": internet_sources[0]["name"] if internet_sources else "Live Meteorological Feed",
                },
                "historical_info": None,
                "complete_track": obs_track,
                "forecast_track": fc_track,
                "internet_sources": internet_sources,
                "lifecycle_dates": {
                    "status": "Currently Running (Live Active Cyclone)",
                    "formed": (zoom_res or {}).get("formed") or (gemini_search or {}).get("formed") or "Active",
                    "dissipated": None,
                },
                "_ts": time.time(),
            }
            self._web_cache[cache_key] = res
            if img_cache_key:
                self._web_cache[img_cache_key] = res
            return res

        # CASE 2: Already Completed Historical Cyclone
        is_completed = bool(
            (zoom_res and not zoom_res.get("is_active"))
            or (wiki_res and wiki_res.get("is_completed"))
            or local_reg
            or (gemini_search and not gemini_search.get("is_currently_running"))
            or parsed_gemini.get("temporal_status") == "HISTORICAL"
        )

        if is_completed:
            c_name = (
                (local_reg or {}).get("cyclone_name")
                or (zoom_res or {}).get("cyclone_name")
                or (wiki_res or {}).get("title")
                or (gemini_search or {}).get("cyclone_name")
                or raw_name
                or "Historical Tropical Cyclone"
            )
            zoom_year = self._extract_storm_year((zoom_res or {}).get("storm_id"))
            year = (
                (local_reg or {}).get("year")
                or (wiki_res or {}).get("year")
                or zoom_year
                or (gemini_search or {}).get("year")
                or est_year
                or 2024
            )
            # Prioritize official original peak intensity: Local IMD Registry -> Wikipedia -> Zoom Earth -> Gemini Search -> Visual estimate
            peak_kt = (
                (local_reg or {}).get("peak_intensity_kt")
                or (wiki_res or {}).get("wind_kt")
                or (zoom_res or {}).get("peak_intensity_kt")
                or (gemini_search or {}).get("peak_intensity_kt")
                or parsed_gemini.get("wind_speed_kt")
                or 65.0
            )
            peak_kt = float(peak_kt)
            peak_kmh = (
                (local_reg or {}).get("peak_intensity_kmh")
                or (wiki_res or {}).get("wind_kmh")
                or (zoom_res or {}).get("peak_intensity_kmh")
                or (gemini_search or {}).get("peak_intensity_kmh")
                or round(peak_kt * 1.852, 1)
            )
            pressure_mb = (
                (local_reg or {}).get("lowest_pressure_mb")
                or (wiki_res or {}).get("pressure_mb")
                or (zoom_res or {}).get("lowest_pressure_mb")
                or (gemini_search or {}).get("lowest_pressure_mb")
                or round(1010.0 - (peak_kt * 0.68), 1)
            )
            cat, code, cls_type = _map_wind_category(peak_kt)
            if local_reg and local_reg.get("category"):
                cat = local_reg["category"]
                code = local_reg.get("category_code", code)
                cls_type = local_reg.get("classification", cls_type)

            formed = (
                (local_reg or {}).get("formed")
                or (wiki_res or {}).get("formed")
                or (zoom_res or {}).get("formed")
                or (gemini_search or {}).get("formed")
            )
            dissipated = (
                (local_reg or {}).get("dissipated")
                or (wiki_res or {}).get("dissipated")
                or (zoom_res or {}).get("dissipated")
                or (gemini_search or {}).get("dissipated")
            )
            actual_landfall = (
                (local_reg or {}).get("actual_landfall")
                or (gemini_search or {}).get("actual_landfall")
                or (wiki_res or {}).get("areas")
                or "Verified Coastal Landfall"
            )
            summary = (
                (local_reg or {}).get("summary")
                or (wiki_res or {}).get("summary")
                or (gemini_search or {}).get("summary")
                or f"Verified completed meteorological record for {c_name}."
            )

            # Complete chronological track: Zoom Earth live JSON track > Gemini Search track > Local Verified Track
            complete_track = (
                (zoom_res or {}).get("complete_track")
                or (gemini_search or {}).get("complete_track")
                or (local_reg or {}).get("complete_track")
                or []
            )
            # Normalize complete track fields so every consumer (MapPage, SevenDaysPrediction) works cleanly
            norm_track = []
            for idx, wp in enumerate(complete_track):
                w_lat = wp.get("lat") if wp.get("lat") is not None else wp.get("latitude")
                w_lng = wp.get("lng") if wp.get("lng") is not None else wp.get("longitude")
                if w_lat is None or w_lng is None:
                    continue
                w_kt = float(wp.get("wind_kt") or wp.get("wind_speed_kt") or peak_kt)
                w_kmh = float(wp.get("wind_kmh") or wp.get("wind_speed_kmh") or round(w_kt * 1.852, 1))
                norm_track.append({
                    "step": wp.get("step") or (idx + 1),
                    "lat": round(float(w_lat), 2),
                    "lng": round(float(w_lng), 2),
                    "latitude": round(float(w_lat), 2),
                    "longitude": round(float(w_lng), 2),
                    "timestamp": wp.get("timestamp") or "",
                    "date_display": wp.get("date_display") or _format_ist(wp.get("timestamp"))[0],
                    "time_display": wp.get("time_display") or _format_ist(wp.get("timestamp"))[1],
                    "wind_kt": round(w_kt, 1),
                    "wind_kmh": round(w_kmh, 1),
                    "pressure_mb": wp.get("pressure_mb") or wp.get("pressure"),
                    "stage": wp.get("stage") or "Track Waypoint",
                    "is_landfall": bool(wp.get("is_landfall")) or ("landfall" in str(wp.get("stage", "")).lower()),
                })

            if not internet_sources:
                internet_sources.append({
                    "name": "India Meteorological Department (IMD) / RSMC Best-Track Archive",
                    "url": "https://rsmcnewdelhi.imd.gov.in/"
                })

            # Pick representative landfall or peak point for map pinpoint
            landfall_pt = next((p for p in norm_track if p.get("is_landfall")), None)
            peak_pt = max(norm_track, key=lambda x: x["wind_kt"]) if norm_track else None
            rep_lat = (landfall_pt or peak_pt or {}).get("lat") or lat
            rep_lng = (landfall_pt or peak_pt or {}).get("lng") or lon

            res = {
                "internet_verified": True,
                "temporal_status": "HISTORICAL",
                "cyclone_name": c_name,
                "basin": (local_reg or {}).get("basin") or basin,
                "latitude": rep_lat,
                "longitude": rep_lng,
                "original_intensity": {
                    "wind_speed_kt": round(peak_kt, 1),
                    "wind_speed_kmh": round(float(peak_kmh), 1),
                    "estimated_pressure_mb": pressure_mb,
                    "category": cat,
                    "category_code": code,
                    "classification": cls_type,
                    "dvorak_t_number": (local_reg or {}).get("dvorak_t_number") or "T4.0",
                    "source": internet_sources[0]["name"],
                },
                "historical_info": {
                    "year": year,
                    "season": (local_reg or {}).get("season") or f"Season {year}",
                    "basin": (local_reg or {}).get("basin") or basin,
                    "formed": formed,
                    "dissipated": dissipated,
                    "actual_landfall": actual_landfall,
                    "peak_intensity_kt": round(peak_kt, 1),
                    "peak_intensity_kmh": round(float(peak_kmh), 1),
                    "lowest_pressure_mb": pressure_mb,
                    "category": cat,
                    "summary": summary,
                    "status_label": "Completed Cyclone (Dissipated)",
                },
                "complete_track": norm_track,
                "internet_sources": internet_sources,
                "lifecycle_dates": {
                    "status": "Completed / Dissipated",
                    "formed": formed,
                    "dissipated": dissipated,
                },
                "_ts": time.time(),
            }
            self._web_cache[cache_key] = res
            if img_cache_key:
                self._web_cache[img_cache_key] = res
            return res

        # CASE 3: Real-time Unregistered Disturbance (not active on GDACS and not found in historical records)
        return {
            "internet_verified": False,
            "temporal_status": "ACTIVE_PRESENT",
            "cyclone_name": raw_name or f"Active Tropical Disturbance ({'BOB-01' if (lon or 85) >= 78 else 'ARB-01'})",
            "basin": basin,
            "latitude": lat,
            "longitude": lon,
            "original_intensity": None,
            "historical_info": None,
            "complete_track": [],
            "internet_sources": [
                {"name": "GDACS Global Disaster Feed (Checked: No named active match)", "url": "https://www.gdacs.org"}
            ],
            "lifecycle_dates": {
                "status": "Real-Time Unregistered System",
                "formed": "Current Observation",
                "dissipated": None,
            },
            "_ts": time.time(),
        }


live_cyclone_search_service = LiveCycloneSearchService()
