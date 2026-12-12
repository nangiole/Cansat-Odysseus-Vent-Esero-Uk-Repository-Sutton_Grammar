import cv2
import numpy as np
import math

# ==============================================================================
# 1. LOAD BASELINE CHART & DEFINE LAUNCH SITE CALIBRATION
# ==============================================================================
chart = cv2.imread("morning_synoptic_crop.png")
if chart is None:
    raise FileNotFoundError("Could not find 'morning_synoptic_crop.png'. Check the file path.")

LAUNCH_X, LAUNCH_Y = 420, 310   # Pixel coordinates of your launch site on the cropped chart
LOCAL_RADIUS_PX = 95            # Represents ~30 km valid forecast radius around launch site
ISOBAR_SPACING_PX = 80          # Pixel distance between two adjacent 4 hPa isobars near launch site
ISOBAR_NORMAL_DEG = 45          # Compass angle perpendicular to isobars pointing toward LOWER pressure

# ==============================================================================
# 2. MANUAL INPUTS (+3 HOUR FORECAST VALUES FROM C++ & GROUND STATION)
# ==============================================================================
# +3 hour predicted wind values (from wind_predict.cpp)
predicted_speed_ms = 6.9
predicted_wind_deg = 250

# Pressure values (from BME280 ground station)
mslp_now_hpa = 1013.2           # Current sea-level-adjusted BME280 pressure at ground station
delta_p_3hr = -2.4              # 3-hour MSLP change (hPa) used to project isobars +3 hours ahead

# ==============================================================================
# 3. HELPER FUNCTION: DRAW METEOROLOGICAL WIND BARB (IN KNOTS)
# ==============================================================================
def draw_wind_barb(img, origin_x, origin_y, wind_from_deg, speed_ms, color, staff_len=48):
    knots = speed_ms * 1.94384
    # Round to nearest 5 knots
    rem = int(round(knots / 5.0) * 5)

    # Staff points INTO the wind (direction wind is blowing FROM)
    rad = math.radians(wind_from_deg - 90)
    tip_x = int(origin_x + staff_len * math.cos(rad))
    tip_y = int(origin_y + staff_len * math.sin(rad))
    cv2.line(img, (origin_x, origin_y), (tip_x, tip_y), color, 2, lineType=cv2.LINE_AA)

    # Feathers point counter-clockwise (Northern Hemisphere standard: toward low pressure)
    feather_rad = rad - math.pi / 3
    pos_along = 0

    # 50-knot pennants (triangles)
    while rem >= 50:
        p1 = (int(tip_x - pos_along * math.cos(rad)), int(tip_y - pos_along * math.sin(rad)))
        p2 = (int(tip_x - (pos_along + 10) * math.cos(rad)), int(tip_y - (pos_along + 10) * math.sin(rad)))
        p3 = (int(p1[0] + 14 * math.cos(feather_rad)), int(p1[1] + 14 * math.sin(feather_rad)))
        cv2.fillPoly(img, [np.array([p1, p2, p3])], color)
        pos_along += 13
        rem -= 50

    # 10-knot long feathers
    while rem >= 10:
        base_x = int(tip_x - pos_along * math.cos(rad))
        base_y = int(tip_y - pos_along * math.sin(rad))
        end_x = int(base_x + 14 * math.cos(feather_rad))
        end_y = int(base_y + 14 * math.sin(feather_rad))
        cv2.line(img, (base_x, base_y), (end_x, end_y), color, 2, lineType=cv2.LINE_AA)
        pos_along += 7
        rem -= 10

    # 5-knot half feather (offset slightly inward if it's the only feather)
    if rem >= 5:
        if pos_along == 0:
            pos_along = 6
        base_x = int(tip_x - pos_along * math.cos(rad))
        base_y = int(tip_y - pos_along * math.sin(rad))
        end_x = int(base_x + 8 * math.cos(feather_rad))
        end_y = int(base_y + 8 * math.sin(feather_rad))
        cv2.line(img, (base_x, base_y), (end_x, end_y), color, 2, lineType=cv2.LINE_AA)

# ==============================================================================
# 4. REMOVE ORIGINAL ISOBARS INSIDE 30 KM ZONE & DRAW +3 HR FORECAST ISOBARS
# ==============================================================================
y_min, y_max = max(0, LAUNCH_Y - LOCAL_RADIUS_PX), min(chart.shape[0], LAUNCH_Y + LOCAL_RADIUS_PX)
x_min, x_max = max(0, LAUNCH_X - LOCAL_RADIUS_PX), min(chart.shape[1], LAUNCH_X + LOCAL_RADIUS_PX)
patch = chart[y_min:y_max, x_min:x_max].copy()

yy, xx = np.ogrid[y_min:y_max, x_min:x_max]
circle_mask = ((xx - LAUNCH_X) ** 2 + (yy - LAUNCH_Y) ** 2) <= (LOCAL_RADIUS_PX - 3) ** 2
dark_pixels = (patch[:, :, 0] < 95) & (patch[:, :, 1] < 95) & (patch[:, :, 2] < 95) & circle_mask

bg_color = np.median(patch[~dark_pixels], axis=0).astype(np.uint8)
patch[dark_pixels] = bg_color
chart[y_min:y_max, x_min:x_max] = patch

# Draw the 30 km validity ring & launch site dot
cv2.circle(chart, (LAUNCH_X, LAUNCH_Y), LOCAL_RADIUS_PX, (90, 90, 90), 2, lineType=cv2.LINE_AA)
cv2.circle(chart, (LAUNCH_X, LAUNCH_Y), 4, (0, 0, 255), -1)

# Project all 4 hPa isobars +3 hours ahead via Petterssen's kinematic formula
base_isobar_hpa = round(mslp_now_hpa / 4.0) * 4
kinematic_shift_px = (-delta_p_3hr / 4.0) * ISOBAR_SPACING_PX
rad = math.radians(ISOBAR_NORMAL_DEG)
perp_rad = rad + math.pi / 2

for step in [-2, -1, 0, 1, 2]:
    isobar_val = base_isobar_hpa + (step * 4)
    initial_offset_px = ((mslp_now_hpa - isobar_val) / 4.0) * ISOBAR_SPACING_PX
    forecast_offset_px = initial_offset_px + kinematic_shift_px

    if abs(forecast_offset_px) < (LOCAL_RADIUS_PX - 10):
        cx = int(LAUNCH_X + forecast_offset_px * math.cos(rad))
        cy = int(LAUNCH_Y + forecast_offset_px * math.sin(rad))

        half_chord = int(math.sqrt(max(0, (LOCAL_RADIUS_PX - 4) ** 2 - forecast_offset_px ** 2)))
        x1 = int(cx + half_chord * math.cos(perp_rad))
        y1 = int(cy + half_chord * math.sin(perp_rad))
        x2 = int(cx - half_chord * math.cos(perp_rad))
        y2 = int(cy - half_chord * math.sin(perp_rad))

        cv2.line(chart, (x1, y1), (x2, y2), (220, 140, 0), 2, lineType=cv2.LINE_AA)
        cv2.putText(chart, f"{int(isobar_val)}", (cx + 5, cy - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 90, 0), 2, lineType=cv2.LINE_AA)

# ==============================================================================
# 5. DRAW +3 HR PREDICTED METEOROLOGICAL WIND BARB ONLY
# ==============================================================================
draw_wind_barb(chart, LAUNCH_X, LAUNCH_Y, predicted_wind_deg, predicted_speed_ms, (0, 165, 0))

# ==============================================================================
# 6. SAVE WEBSITE-READY PNG IMAGE
# ==============================================================================
cv2.imwrite("forecast_3hr_synoptic.png", chart)
print("Saved +3 hour forecast chart to 'forecast_3hr_synoptic.png'")