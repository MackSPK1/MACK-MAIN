"""Line inventory: total length of linework grouped by layer, line weight and color, in feet per view.
This is how you spot which group is pipe (or wall, or duct) before running the fitting takeoff."""
import math


def inventory(sheet, sc, top=40):
    tb = sc["title_block"]
    views = {v["id"]: v for v in sc["views"]}
    groups = {}
    for x0, y0, x1, y1, pid in sheet["segs"]:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if tb and tb[0] <= mx <= tb[2] and tb[1] <= my <= tb[3]:
            continue
        if pid < 0:
            key = ("(lines read from image)", None, None)
        else:
            p = sheet["paths"][pid]
            key = (p["layer"], p["width"], p["color"])
        g = groups.setdefault(key, {"segments": 0, "length_pts": 0.0, "feet_by_view": {}, "unscaled_pts": 0.0,
                                    "trust": set()})
        L = math.hypot(x1 - x0, y1 - y0)
        g["segments"] += 1
        g["length_pts"] += L
        vid = sc["view_at"](mx, my)
        v = views.get(vid)
        if v and v["pts_per_ft"]:
            g["feet_by_view"][str(vid)] = g["feet_by_view"].get(str(vid), 0.0) + L / v["pts_per_ft"]
            g["trust"].add(v["check"]["trust"])
        else:
            g["unscaled_pts"] += L
    out = []
    for (layer, width, color), g in groups.items():
        ft = sum(g["feet_by_view"].values())
        trust = "stop" if "stop" in g["trust"] else "check" if "check" in g["trust"] else "ok" if g["trust"] else "none"
        out.append({"layer": layer, "width": width, "color": color, "segments": g["segments"],
                    "length_pts": round(g["length_pts"], 1),
                    "feet_total": round(ft, 1),
                    "feet_by_view": {k: round(v, 1) for k, v in g["feet_by_view"].items()},
                    "unscaled_pts": round(g["unscaled_pts"], 1), "scale_trust": trust})
    out.sort(key=lambda g: -g["length_pts"])
    return out[:top]
