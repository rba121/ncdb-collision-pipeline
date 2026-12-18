"""Build reference/code_lookup.csv for the three fields the analytics tables label.
Descriptions are written from the NCDB data dictionary as I know it. VERIFY each line against
the official dictionary PDF before you publish (see docs/data-rules.md)."""
import csv
ROWS = [
 ("C_WTHR","1","Clear and sunny"),("C_WTHR","2","Overcast, cloudy but no precipitation"),
 ("C_WTHR","3","Raining"),("C_WTHR","4","Snowing, not including drifting snow"),
 ("C_WTHR","5","Freezing rain, sleet, hail"),("C_WTHR","6","Visibility limitation"),
 ("C_WTHR","7","Strong wind"),
 ("C_RSUR","1","Dry, normal"),("C_RSUR","2","Wet"),("C_RSUR","3","Snow (fresh, loose)"),
 ("C_RSUR","4","Slush, wet snow"),("C_RSUR","5","Icy, packed snow"),
 ("C_RSUR","6","Sand/gravel/dirt"),("C_RSUR","7","Muddy"),("C_RSUR","8","Oil"),("C_RSUR","9","Flooded"),
 ("P_USER","1","Motor vehicle driver"),("P_USER","2","Motor vehicle passenger"),
 ("P_USER","3","Pedestrian"),("P_USER","4","Bicyclist"),("P_USER","5","Motorcyclist"),
]
with open("reference/code_lookup.csv","w",newline="") as f:
    w = csv.writer(f); w.writerow(["field","code","description"]); w.writerows(ROWS)
print("wrote", len(ROWS), "rows")
