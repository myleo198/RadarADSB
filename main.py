import sys
import os
import subprocess
import importlib.util
import site
import time
from datetime import datetime

# ==============================================================================
# HỆ THỐNG TỰ ĐỘNG NHẬN DIỆN VÀ CÀI ĐẶT THƯ VIỆN KHỞI ĐỘNG (PYTHON 3.14+)
# ==============================================================================
def force_add_user_site():
    """Ép Python nhận diện thư mục cài đặt --user trên Python 3.14+"""
    try:
        user_site = site.getusersitepackages()
        if user_site not in sys.path:
            sys.path.append(user_site)
        
        user_base = site.getuserbase()
        scripts_path = os.path.join(user_base, "Scripts")
        current_path = os.environ.get("PATH", "")
        if scripts_path not in current_path:
            os.environ["PATH"] = current_path + os.pathsep + scripts_path
    except Exception:
        pass

def check_and_install_dependencies():
    """Hệ thống kiểm tra đa tầng và tự động tái khởi động"""
    force_add_user_site()
    
    required_libs = {
        "requests": "requests",
        "pandas": "pandas",
        "PyQt6": "PyQt6",
        "PyQt6-WebEngine": "PyQt6.QtWebEngineWidgets"
    }
    
    missing_libs = []
    for pip_name, module_name in required_libs.items():
        if importlib.util.find_spec(module_name) is None:
            missing_libs.append(pip_name)

    if missing_libs:
        print("\n" + "="*60)
        print(f"[TRẠM KIỂM SOÁT] Hệ thống đang chạy trên Python {sys.version.split()[0]}")
        print("="*60)
        print(f"Đang phát hiện thiếu hụt linh kiện: {', '.join(missing_libs)}")
        print("Nô tài đang tiến hành tự động bù đắp...")
        
        try:
            python_exe = sys.executable
            # 1. Nâng cấp pip để đảm bảo tương thích
            subprocess.check_call([python_exe, "-m", "pip", "install", "--upgrade", "pip", "--user", "--quiet"])
            
            # 2. Cài đặt các thư viện thiếu hụt
            for lib in missing_libs:
                print(f"--- Đang tích hợp: {lib} ---")
                subprocess.check_call([python_exe, "-m", "pip", "install", lib, "--user", "--no-warn-script-location"])
            
            print("\n✅ Tích hợp thành công! Hệ thống đang tự động khởi động lại...")
            time.sleep(2)
            
            # 3. Thay thế tiến trình hiện tại bằng tiến trình mới để nhận thư viện ngay lập tức
            os.execl(python_exe, python_exe, *sys.argv)
            
        except Exception as e:
            print(f"\n❌ Lỗi nghiêm trọng trong quá trình bảo trì: {e}")
            input("Bệ hạ vui lòng nhấn Enter để thoát...")
            sys.exit(1)

# Chạy kiểm tra và cài đặt NGAY LẬP TỨC trước khi thực hiện bất cứ lệnh nào khác
check_and_install_dependencies()

# ==============================================================================
# NẠP CÁC THƯ VIỆN BÊN THỨ 3 SAU KHI ĐÃ ĐẢM BẢO CHÚNG TỒN TẠI
# ==============================================================================
import json
import requests
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QFrame, QPushButton, QDialog,
                             QFormLayout, QLineEdit, QCheckBox, QMessageBox,
                             QFileDialog, QProgressBar, QScrollArea)
from PyQt6.QtCore import QTimer, QThread, pyqtSignal, QUrl, Qt
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
import webbrowser

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

# ==============================================================================
# QUẢN LÝ CACHE & LỊCH SỬ TÍCH HỢP TẠI THƯ MỤC GỐC THEO THÁNH CHỈ
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RADAR_CACHE_FILE = os.path.join(BASE_DIR, "radar_cache.json")
CACHE_FILE = os.path.join(BASE_DIR, "aero_cache_history.json")
TEMP_CACHE_FILE = os.path.join(BASE_DIR, "temp_filtered_cache.json")

TARGET_FILES = [
    'VNtinhthanh34.geojson', 'airports.csv', 'airport-frequencies.csv', 
    'countries.csv', 'navaids.csv', 'runways.csv', 
    'router.csv', 'airports-extended.dat', 'airlines.dat',
    'Airline Dataset Updated - v2.csv',
    'awy.dat', 'carrier_nav.dat', 'fix.dat', 'nav.dat', 'poi.dat',
    'range.high', 'range.low', 'range.term', 'TACAN_freq.dat'
]

# Nô tài khởi tạo cấu trúc json hợp nhất tại thư mục gốc
def init_radar_cache():
    if not os.path.exists(RADAR_CACHE_FILE):
        default_structure = {
            "api_keys": {
                "opensky_client_id": "", "opensky_client_secret": "",
                "airlabs_key": "", "airlabs_enabled": False,
                "aviationstack_key": "", "aviationstack_enabled": False,
                "opensky_calls": 0, "airlabs_calls": 0, "aviationstack_calls": 0,
                "map_lat": 19.9033, "map_lon": 105.4683, "map_zoom": 7,
                "last_csv_folder": "",
                "last_file_status": {},
                "selected_files": {f: True for f in TARGET_FILES}
            },
            "api_history": []
        }
        try:
            with open(RADAR_CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(default_structure, f, indent=4)
        except:
            pass

init_radar_cache()

def load_config():
    init_radar_cache()
    try:
        with open(RADAR_CACHE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            config = data.get("api_keys", {})
            if "map_lat" not in config: config["map_lat"] = 19.9033
            if "map_lon" not in config: config["map_lon"] = 105.4683
            if "map_zoom" not in config: config["map_zoom"] = 7
            if "last_csv_folder" not in config: config["last_csv_folder"] = ""
            if "last_file_status" not in config: config["last_file_status"] = {}
            if "selected_files" not in config: 
                config["selected_files"] = {f: True for f in TARGET_FILES}
            return config
    except:
        pass
    return {
        "opensky_client_id": "", "opensky_client_secret": "",
        "airlabs_key": "", "airlabs_enabled": False,
        "aviationstack_key": "", "aviationstack_enabled": False,
        "opensky_calls": 0, "airlabs_calls": 0, "aviationstack_calls": 0,
        "map_lat": 19.9033, "map_lon": 105.4683, "map_zoom": 7,
        "last_csv_folder": "",
        "last_file_status": {},
        "selected_files": {f: True for f in TARGET_FILES}
    }

def save_config(config_data):
    init_radar_cache()
    try:
        with open(RADAR_CACHE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except:
        data = {"api_keys": {}, "api_history": []}
    
    data["api_keys"] = config_data
    try:
        with open(RADAR_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except:
        pass

def log_api_call(api_name, url, status):
    init_radar_cache()
    try:
        with open(RADAR_CACHE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        history = data.get("api_history", [])
        history.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "api_name": api_name,
            "url": url,
            "status": status
        })
        
        if len(history) > 1000:
            history = history[-1000:]
            
        data["api_history"] = history
        with open(RADAR_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except:
        pass

def in_sea_region(lat, lon):
    return 5.0 <= lat <= 25.0 and 97.0 <= lon <= 120.0

def find_file(base_folder, filename):
    p1 = os.path.join(base_folder, filename)
    p2 = os.path.join(base_folder, 'dat', filename)
    if os.path.exists(p1): return p1
    if os.path.exists(p2): return p2
    return None

class ModernDataLoaderThread(QThread):
    progress_update = pyqtSignal(str, int)
    csv_data_ready = pyqtSignal(str)
    local_map_ready = pyqtSignal(str)
    file_status_ready = pyqtSignal(dict) 
    error_occurred = pyqtSignal(str)

    def __init__(self, folder_path, enabled_files):
        super().__init__()
        self.folder_path = folder_path
        self.enabled_files = enabled_files 

    def run(self):
        try:
            loaded_files = {f: False for f in TARGET_FILES}

            if 'VNtinhthanh34.geojson' in self.enabled_files:
                geojson_path = find_file(self.folder_path, 'VNtinhthanh34.geojson')
                if geojson_path:
                    self.progress_update.emit("Đang nạp đường dẫn Bản đồ cục bộ...", 2)
                    self.local_map_ready.emit(os.path.abspath(geojson_path))
                    loaded_files['VNtinhthanh34.geojson'] = True

            if not HAS_PANDAS:
                self.error_occurred.emit("Thiếu thư viện Pandas! Vui lòng chạy: pip install pandas")
                return

            geo_data = {"airports": [], "navaids": [], "runways": [], "routes": [], "fg_fixes": [], "fg_airways": []}
            apt_coords_dict = {}

            self.progress_update.emit("Đang phân tích dữ liệu không gian Flightgear...", 5)
            
            fix_dict = {}
            navaid_dict = {}
            awy_dict = {}

            if 'fix.dat' in self.enabled_files:
                fix_path = find_file(self.folder_path, 'fix.dat')
                if fix_path:
                    with open(fix_path, 'r', encoding='utf-8', errors='ignore') as f:
                        for line in f:
                            parts = line.strip().split()
                            if len(parts) == 3 and not parts[0].isalpha():
                                try:
                                    lat, lon = float(parts[0]), float(parts[1])
                                    if in_sea_region(lat, lon):
                                        coord_key = (round(lat, 3), round(lon, 3))
                                        if coord_key not in fix_dict: fix_dict[coord_key] = set()
                                        fix_dict[coord_key].add(parts[2])
                                except: pass
                    loaded_files['fix.dat'] = True

            if 'poi.dat' in self.enabled_files:
                poi_path = find_file(self.folder_path, 'poi.dat')
                if poi_path:
                    with open(poi_path, 'r', encoding='utf-8', errors='ignore') as f:
                        for line in f:
                            parts = line.strip().split()
                            if len(parts) >= 4 and parts[0].isdigit():
                                try:
                                    lat, lon = float(parts[1]), float(parts[2])
                                    if in_sea_region(lat, lon):
                                        coord_key = (round(lat, 3), round(lon, 3))
                                        if coord_key not in fix_dict: fix_dict[coord_key] = set()
                                        fix_dict[coord_key].add(" ".join(parts[3:]))
                                except: pass
                    loaded_files['poi.dat'] = True

            for (lat, lon), names in fix_dict.items():
                geo_data['fg_fixes'].append({"lat": lat, "lon": lon, "name": " | ".join(names)})

            for nav_file in ['nav.dat', 'carrier_nav.dat']:
                if nav_file in self.enabled_files:
                    n_path = find_file(self.folder_path, nav_file)
                    if n_path:
                        with open(n_path, 'r', encoding='utf-8', errors='ignore') as f:
                            for line in f:
                                parts = line.strip().split()
                                if len(parts) >= 8 and parts[0].isdigit():
                                    try:
                                        lat, lon = float(parts[1]), float(parts[2])
                                        if in_sea_region(lat, lon):
                                            coord_key = (round(lat, 3), round(lon, 3))
                                            if coord_key not in navaid_dict: navaid_dict[coord_key] = set()
                                            name = f"{parts[7]} ({" ".join(parts[8:])} - FG_{parts[0]} - {parts[4]})"
                                            navaid_dict[coord_key].add(name)
                                    except: pass
                        loaded_files[nav_file] = True

            if 'awy.dat' in self.enabled_files:
                awy_path = find_file(self.folder_path, 'awy.dat')
                if awy_path:
                    with open(awy_path, 'r', encoding='utf-8', errors='ignore') as f:
                        for line in f:
                            parts = line.strip().split()
                            if len(parts) >= 9 and not line.startswith('I') and not line.startswith('640'):
                                try:
                                    lat1, lon1, lat2, lon2 = float(parts[1]), float(parts[2]), float(parts[4]), float(parts[5])
                                    if in_sea_region(lat1, lon1) or in_sea_region(lat2, lon2):
                                        coord_key = tuple(sorted([(round(lat1, 3), round(lon1, 3)), (round(lat2, 3), round(lon2, 3))]))
                                        if coord_key not in awy_dict: awy_dict[coord_key] = set()
                                        awy_dict[coord_key].add(" ".join(parts[8:]))
                                except: pass
                    loaded_files['awy.dat'] = True

            for coords, names in awy_dict.items():
                geo_data['fg_airways'].append({
                    "coords": [list(coords[0]), list(coords[1])],
                    "name": " | ".join(names)
                })

            for aux_file in ['range.high', 'range.low', 'range.term', 'TACAN_freq.dat']:
                if aux_file in self.enabled_files and find_file(self.folder_path, aux_file):
                    loaded_files[aux_file] = True

            if HAS_PANDAS:
                if 'airports-extended.dat' in self.enabled_files:
                    ext_path = find_file(self.folder_path, "airports-extended.dat")
                    if ext_path:
                        self.progress_update.emit("Pandas đang nạp Sân bay Mở rộng (.dat)...", 15)
                        df_ext = pd.read_csv(ext_path, header=None, names=['id', 'name', 'city', 'country', 'iata', 'icao', 'lat', 'lon', 'elev', 'tz', 'dst', 'tz_db', 'type', 'source'], na_values=['\\N'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                        df_ext = df_ext.dropna(subset=['lat', 'lon'])
                        for _, row in df_ext.iterrows():
                            icao, iata = str(row['icao']) if pd.notna(row['icao']) else "", str(row['iata']) if pd.notna(row['iata']) else ""
                            lat, lon = float(row['lat']), float(row['lon'])
                            ident = icao if icao else iata
                            if not ident: continue
                            if icao: apt_coords_dict[icao] = [lat, lon]
                            if iata: apt_coords_dict[iata] = [lat, lon]
                            apt_coords_dict[str(row['name'])] = [lat, lon] 
                            if in_sea_region(lat, lon):
                                geo_data['airports'].append({"lat": lat, "lon": lon, "name": str(row['name']), "type": str(row['type']) if pd.notna(row['type']) else "extended", "ident": ident, "elev": str(row['elev']) if pd.notna(row['elev']) else "0", "country": str(row['country']), "freqs": "Dữ liệu mở rộng (.dat)"})
                        loaded_files['airports-extended.dat'] = True

                if 'airports.csv' in self.enabled_files:
                    apt_path = find_file(self.folder_path, "airports.csv")
                    freq_path = find_file(self.folder_path, "airport-frequencies.csv")
                    country_path = find_file(self.folder_path, "countries.csv")
                    
                    if apt_path:
                        self.progress_update.emit("Pandas đang lọc dữ liệu Sân bay chính...", 25)
                        df_apt = pd.read_csv(apt_path, usecols=lambda c: c in ['ident', 'type', 'name', 'latitude_deg', 'longitude_deg', 'elevation_ft', 'iso_country', 'iata_code'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                        df_apt = df_apt.dropna(subset=['latitude_deg', 'longitude_deg'])
                        
                        for _, r in df_apt.iterrows():
                            lat, lon = float(r['latitude_deg']), float(r['longitude_deg'])
                            apt_coords_dict[str(r['ident'])] = [lat, lon]
                            if 'iata_code' in r and pd.notna(r['iata_code']): apt_coords_dict[str(r['iata_code'])] = [lat, lon]
                            apt_coords_dict[str(r['name'])] = [lat, lon]

                        df_apt = df_apt[~df_apt['type'].isin(['closed', 'small_airport', 'heliport'])]
                        loaded_files['airports.csv'] = True
                        
                        if 'countries.csv' in self.enabled_files and country_path:
                            self.progress_update.emit("Pandas đang đồng bộ tên Quốc gia...", 35)
                            df_country = pd.read_csv(country_path, usecols=['code', 'name'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                            df_country = df_country.rename(columns={'name': 'country_name'})
                            df_apt = pd.merge(df_apt, df_country, left_on='iso_country', right_on='code', how='left')
                            df_apt['country_name'] = df_apt['country_name'].fillna("Unknown")
                            loaded_files['countries.csv'] = True
                        else:
                            df_apt['country_name'] = "Unknown"

                        if 'airport-frequencies.csv' in self.enabled_files and freq_path:
                            self.progress_update.emit("Pandas đang gộp Tần số...", 45)
                            df_freq = pd.read_csv(freq_path, usecols=['airport_ident', 'type', 'frequency_mhz'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                            df_freq = df_freq.dropna(subset=['airport_ident'])
                            df_freq['freq_str'] = df_freq['type'].astype(str) + ": " + df_freq['frequency_mhz'].astype(str) + " MHz"
                            df_freq_grouped = df_freq.groupby('airport_ident')['freq_str'].apply(lambda x: '<br>'.join(x)).reset_index()
                            df_apt = pd.merge(df_apt, df_freq_grouped, left_on='ident', right_on='airport_ident', how='left')
                            df_apt['freq_str'] = df_apt['freq_str'].fillna("Không có dữ liệu")
                            loaded_files['airport-frequencies.csv'] = True
                        else:
                            df_apt['freq_str'] = "Không có file tần số"

                        df_apt = df_apt.fillna("") 
                        self.progress_update.emit("Đang trích xuất dữ liệu Sân bay...", 55)
                        for _, row in df_apt.iterrows():
                            if in_sea_region(float(row['latitude_deg']), float(row['longitude_deg'])):
                                geo_data['airports'].append({"lat": float(row['latitude_deg']), "lon": float(row['longitude_deg']), "name": str(row['name']), "type": str(row['type']), "ident": str(row['ident']), "elev": str(row['elevation_ft']), "country": str(row.get('country_name', 'Unknown')), "freqs": str(row['freq_str'])})

                if 'navaids.csv' in self.enabled_files:
                    nav_path = find_file(self.folder_path, "navaids.csv")
                    if nav_path:
                        self.progress_update.emit("Pandas đang nạp hệ thống Đài VOR/NDB...", 65)
                        df_nav = pd.read_csv(nav_path, usecols=['ident', 'name', 'type', 'frequency_khz', 'latitude_deg', 'longitude_deg'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                        df_nav = df_nav.dropna(subset=['latitude_deg', 'longitude_deg'])
                        for _, row in df_nav.iterrows():
                            if in_sea_region(float(row['latitude_deg']), float(row['longitude_deg'])):
                                coord_key = (round(float(row['latitude_deg']), 3), round(float(row['longitude_deg']), 3))
                                if coord_key not in navaid_dict: navaid_dict[coord_key] = set()
                                name = f"{row['ident']} ({row['name']} - {row['type']} - {row['frequency_khz']})"
                                navaid_dict[coord_key].add(name)
                        loaded_files['navaids.csv'] = True

                for (lat, lon), names in navaid_dict.items():
                    geo_data['navaids'].append({"lat": lat, "lon": lon, "info": "<hr>".join(names)})

                if 'runways.csv' in self.enabled_files:
                    rwy_path = find_file(self.folder_path, "runways.csv")
                    if rwy_path:
                        self.progress_update.emit("Pandas đang phân tích Đường băng...", 70)
                        df_rwy = pd.read_csv(rwy_path, usecols=['airport_ident', 'le_ident', 'he_ident', 'surface', 'le_latitude_deg', 'le_longitude_deg', 'he_latitude_deg', 'he_longitude_deg'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                        df_rwy = df_rwy.dropna(subset=['le_latitude_deg', 'le_longitude_deg', 'he_latitude_deg', 'he_longitude_deg'])
                        for _, row in df_rwy.iterrows():
                            if in_sea_region(float(row['le_latitude_deg']), float(row['le_longitude_deg'])):
                                geo_data['runways'].append({"apt": str(row['airport_ident']), "le_ident": str(row['le_ident']), "he_ident": str(row['he_ident']), "surface": str(row['surface']), "coords": [[float(row['le_latitude_deg']), float(row['le_longitude_deg'])], [float(row['he_latitude_deg']), float(row['he_longitude_deg'])]]})
                        loaded_files['runways.csv'] = True

                if 'router.csv' in self.enabled_files:
                    router_path = find_file(self.folder_path, "router.csv")
                    if router_path:
                        self.progress_update.emit("Pandas đang tính toán Tuyến bay (Router)...", 75)
                        try:
                            df_router = pd.read_csv(router_path, low_memory=False, encoding='utf-8', encoding_errors='replace')
                            cols_lower = [str(c).lower() for c in df_router.columns]
                            orig_col = next((c for c, cl in zip(df_router.columns, cols_lower) if cl in ['source_airport', 'from', 'departure', 'origin', 'source']), None)
                            dest_col = next((c for c, cl in zip(df_router.columns, cols_lower) if cl in ['destination_airport', 'to', 'arrival', 'destination']), None)
                            lat_col = next((c for c, cl in zip(df_router.columns, cols_lower) if 'lat' in cl), None)
                            lon_col = next((c for c, cl in zip(df_router.columns, cols_lower) if 'lon' in cl), None)
                            route_col = next((c for c, cl in zip(df_router.columns, cols_lower) if 'route' in cl or 'name' in cl or 'ident' in cl or 'airline' in cl), None)

                            commercial_routes_dict = {}
                            if orig_col and dest_col and not (lat_col and lon_col):
                                for _, row in df_router.iterrows():
                                    orig, dest = str(row[orig_col]), str(row[dest_col])
                                    if orig in apt_coords_dict and dest in apt_coords_dict:
                                        if in_sea_region(apt_coords_dict[orig][0], apt_coords_dict[orig][1]):
                                            coord_key = tuple(sorted([(apt_coords_dict[orig][0], apt_coords_dict[orig][1]), (apt_coords_dict[dest][0], apt_coords_dict[dest][1])]))
                                            if coord_key not in commercial_routes_dict: commercial_routes_dict[coord_key] = set()
                                            commercial_routes_dict[coord_key].add(f"{orig}✈{dest}")
                            
                            for coords, infos in commercial_routes_dict.items():
                                geo_data['routes'].append({"coords": list(coords), "info": "Tuyến bay: " + ", ".join(infos), "color": "#3498db"})
                            loaded_files['router.csv'] = True
                        except: pass

                if 'Airline Dataset Updated - v2.csv' in self.enabled_files:
                    dataset_path = find_file(self.folder_path, "Airline Dataset Updated - v2.csv")
                    if dataset_path:
                        self.progress_update.emit("Pandas đang nạp Dữ liệu Hành khách...", 85)
                        try:
                            df_pass = pd.read_csv(dataset_path, usecols=['Airport Name', 'Arrival Airport', 'Flight Status'], low_memory=False, encoding='utf-8', encoding_errors='replace')
                            route_stats = df_pass.groupby(['Airport Name', 'Arrival Airport', 'Flight Status']).size().reset_index(name='Pax')
                            for _, row in route_stats.iterrows():
                                dep_name, arr_code, status, pax = str(row['Airport Name']), str(row['Arrival Airport']), str(row['Flight Status']), row['Pax']
                                dep_coords = apt_coords_dict.get(dep_name)
                                arr_coords = apt_coords_dict.get(arr_code)
                                if dep_coords and arr_coords and in_sea_region(dep_coords[0], dep_coords[1]):
                                    route_color = "#2ecc71" if status != "Delayed" else "#f1c40f"
                                    if status == "Cancelled": route_color = "#e74c3c"
                                    geo_data['routes'].append({"coords": [dep_coords, arr_coords], "info": f"<b>Thương mại</b><br>Từ: {dep_name}<br>Đến: {arr_code}<br>Trạng thái: <b>{status}</b><br>Hành khách: {pax}", "color": route_color})
                            loaded_files['Airline Dataset Updated - v2.csv'] = True
                        except: pass

                if 'airlines.dat' in self.enabled_files:
                    airlines_path = find_file(self.folder_path, "airlines.dat")
                    if airlines_path:
                        loaded_files['airlines.dat'] = True

            self.file_status_ready.emit(loaded_files)
            self.progress_update.emit("Đang lưu lịch sử vào tệp Cache JSON...", 95)
            
            with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(geo_data, f, ensure_ascii=False)

            self.csv_data_ready.emit(os.path.abspath(CACHE_FILE))
            self.progress_update.emit("Hoàn tất xử lý ngoại tuyến!", 100)

        except Exception as e:
            self.error_occurred.emit(f"Lỗi xử lý dữ liệu: {str(e)}")

class ApiSettingsDialog(QDialog):
    def __init__(self, current_config, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cài Đặt Hàm Lượng API (API Keys)")
        self.resize(550, 500)
        self.config = current_config
        
        layout = QVBoxLayout(self)
        
        import_btn = QPushButton("📂 Nhập Cache cấu hình API (radar_cache.json)")
        import_btn.setStyleSheet("background-color: #f39c12; color: white; font-weight: bold; padding: 10px; border-radius: 4px; margin-bottom: 10px;")
        import_btn.clicked.connect(self.import_cache)
        layout.addWidget(import_btn)

        form_layout = QFormLayout()
        
        self.os_client_id_input = QLineEdit(self.config.get("opensky_client_id", ""))
        self.os_secret_input = QLineEdit(self.config.get("opensky_client_secret", ""))
        self.os_secret_input.setEchoMode(QLineEdit.EchoMode.Password)
        
        os_btn = QPushButton("Mở trang web lấy API OpenSky")
        os_btn.clicked.connect(lambda: webbrowser.open("https://opensky-network.org/"))
        
        form_layout.addRow(QLabel("<b>OpenSky Client ID:</b>"), self.os_client_id_input)
        form_layout.addRow(QLabel("<b>OpenSky Secret:</b>"), self.os_secret_input)
        form_layout.addRow("", os_btn)
        
        self.al_key_input = QLineEdit(self.config.get("airlabs_key", ""))
        self.al_enable = QCheckBox("Kích hoạt AirLabs (1000 req/tháng)")
        self.al_enable.setChecked(self.config.get("airlabs_enabled", False))
        
        al_btn = QPushButton("Mở trang web lấy API AirLabs")
        al_btn.clicked.connect(lambda: webbrowser.open("https://airlabs.co/"))
        
        form_layout.addRow(QLabel("<b>AirLabs API Key:</b>"), self.al_key_input)
        form_layout.addRow("", self.al_enable)
        form_layout.addRow("", al_btn)
        
        self.av_key_input = QLineEdit(self.config.get("aviationstack_key", ""))
        self.av_enable = QCheckBox("Kích hoạt AviationStack (100 req/tháng)")
        self.av_enable.setChecked(self.config.get("aviationstack_enabled", False))
        
        av_btn = QPushButton("Mở trang web lấy API AviationStack")
        av_btn.clicked.connect(lambda: webbrowser.open("https://aviationstack.com/"))
        
        form_layout.addRow(QLabel("<b>AviationStack Key:</b>"), self.av_key_input)
        form_layout.addRow("", self.av_enable)
        form_layout.addRow("", av_btn)
        
        adsb_btn = QPushButton("Mở trang web ADSB.fi (API Miễn phí, không cần Key)")
        adsb_btn.clicked.connect(lambda: webbrowser.open("https://adsb.fi/"))
        form_layout.addRow(QLabel("<b>ADSB.fi (Miễn phí):</b>"), adsb_btn)

        layout.addLayout(form_layout)
        
        reset_btn = QPushButton("🔄 Đặt lại bộ đếm Token API")
        reset_btn.setStyleSheet("background-color: #34495e; color: white; padding: 8px;")
        reset_btn.clicked.connect(self.reset_counters)
        layout.addWidget(reset_btn)

        save_btn = QPushButton("Lưu Cài Đặt")
        save_btn.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 10px;")
        save_btn.clicked.connect(self.save_and_close)
        layout.addWidget(save_btn)

    def import_cache(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file radar_cache.json", os.path.dirname(os.path.abspath(__file__)), "JSON Files (*.json)")
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                imported_keys = data.get("api_keys", data)
                
                self.os_client_id_input.setText(imported_keys.get("opensky_client_id", ""))
                self.os_secret_input.setText(imported_keys.get("opensky_client_secret", ""))
                self.al_key_input.setText(imported_keys.get("airlabs_key", ""))
                self.al_enable.setChecked(imported_keys.get("airlabs_enabled", False))
                self.av_key_input.setText(imported_keys.get("aviationstack_key", ""))
                self.av_enable.setChecked(imported_keys.get("aviationstack_enabled", False))
                
                QMessageBox.information(self, "Thành công", "Đã nhập thông số từ Cache thành công! Bệ hạ vui lòng ấn Lưu Cài Đặt bên dưới.")
            except Exception as e:
                QMessageBox.warning(self, "Lỗi", f"Không thể đọc file cache. Có thể định dạng không hợp lệ: {e}")

    def reset_counters(self):
        self.config["opensky_calls"] = 0
        self.config["airlabs_calls"] = 0
        self.config["aviationstack_calls"] = 0
        save_config(self.config)
        QMessageBox.information(self, "Thành công", "Đã đặt lại bộ đếm!")

    def save_and_close(self):
        self.config["opensky_client_id"] = self.os_client_id_input.text().strip()
        self.config["opensky_client_secret"] = self.os_secret_input.text().strip()
        self.config["airlabs_key"] = self.al_key_input.text().strip()
        self.config["airlabs_enabled"] = self.al_enable.isChecked()
        self.config["aviationstack_key"] = self.av_key_input.text().strip()
        self.config["aviationstack_enabled"] = self.av_enable.isChecked()
        save_config(self.config)
        self.accept()

class DataFetcher(QThread):
    data_fetched = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    api_called = pyqtSignal(str)

    def __init__(self, config):
        super().__init__()
        self.config = config

    def run(self):
        planes_dict = {}
        def add_or_update_plane(icao, callsign, lon, lat, alt_m, spd_ms, track, source_name):
            if not lon or not lat: return
            lat_f = float(lat)
            lon_f = float(lon)
            
            if not in_sea_region(lat_f, lon_f):
                return
                
            icao = str(icao).strip().lower()
            callsign = str(callsign).strip().upper() if callsign else ""
            if not icao and not callsign: return
            
            alt_f = float(alt_m) if alt_m else 0
            target_icao = None
            
            if icao and icao in planes_dict:
                target_icao = icao
            if not target_icao and callsign and callsign != "N/A":
                for existing_icao, p in planes_dict.items():
                    if p['callsign'] == callsign:
                        target_icao = existing_icao
                        break
            if not target_icao:
                for existing_icao, p in planes_dict.items():
                    if abs(p['lat'] - lat_f) < 0.02 and abs(p['lon'] - lon_f) < 0.02 and abs(p['alt'] - alt_f) < 500:
                        target_icao = existing_icao
                        if p['callsign'] == "N/A" and callsign: p['callsign'] = callsign
                        break

            if target_icao:
                planes_dict[target_icao]['sources_set'].add(source_name)
            else:
                new_icao = icao if icao else f"gen_{callsign.lower()}"
                planes_dict[new_icao] = {
                    'icao': new_icao, 'callsign': callsign if callsign else "N/A",
                    'lon': lon_f, 'lat': lat_f, 'alt': alt_f,
                    'spd': float(spd_ms) if spd_ms else 0, 'track': float(track) if track else 0,
                    'sources_set': {source_name}
                }

        try:
            url_opensky = "https://opensky-network.org/api/states/all?lamin=5.0&lomin=97.0&lamax=25.0&lomax=120.0"
            auth = (self.config.get("opensky_client_id"), self.config.get("opensky_client_secret")) if self.config.get("opensky_client_id") else None
            res_os = requests.get(url_opensky, auth=auth, timeout=10)
            
            log_url_os = f"{url_opensky} | Auth: {auth[0]}:{auth[1]}" if auth else url_opensky
            log_api_call("OpenSky", log_url_os, res_os.status_code)
            
            self.api_called.emit("opensky")
            if res_os.status_code == 200:
                for s in res_os.json().get('states', []):
                    if s[5] is not None and s[6] is not None:
                        add_or_update_plane(s[0], s[1], s[5], s[6], s[7], s[9], s[10], 'OpenSky')
        except Exception as e:
            log_url_os = f"{url_opensky} | Auth: {auth[0]}:{auth[1]}" if auth else url_opensky
            log_api_call("OpenSky", log_url_os, f"ERROR: {str(e)}")
            pass

        def fetch_readsb(url, source_name):
            try:
                res = requests.get(url, timeout=10)
                log_api_call(source_name, url, res.status_code) 
                if res.status_code == 200:
                    for ac in res.json().get('ac', []):
                        alt_m = ac.get('alt_baro', 0)
                        alt_m = alt_m * 0.3048 if isinstance(alt_m, (int, float)) else 0
                        spd_ms = ac.get('gs', 0)
                        spd_ms = spd_ms * 0.51444 if isinstance(spd_ms, (int, float)) else 0
                        add_or_update_plane(ac.get('hex', ''), ac.get('flight', ''), ac.get('lon'), ac.get('lat'), alt_m, spd_ms, ac.get('track', 0), source_name)
            except Exception as e:
                log_api_call(source_name, url, f"ERROR: {str(e)}") 
                pass

        fetch_readsb("https://api.airplanes.live/v2/point/15.0/110.0/700", 'Airplanes.live')
        fetch_readsb("https://api.adsb.fi/v2/point/15.0/110.0/700", 'ADSB.fi')

        if self.config.get("airlabs_enabled") and self.config.get("airlabs_key"):
            url_al = f"https://airlabs.co/api/v9/flights?api_key={self.config['airlabs_key']}&bbox=5.0,97.0,25.0,120.0"
            try:
                res_al = requests.get(url_al, timeout=10)
                log_api_call("AirLabs", url_al, res_al.status_code) 
                self.api_called.emit("airlabs")
                if res_al.status_code == 200:
                    for ac in res_al.json().get('response', []):
                        spd_kmh = ac.get('speed', 0)
                        spd_ms = spd_kmh / 3.6 if isinstance(spd_kmh, (int, float)) else 0
                        add_or_update_plane(ac.get('hex', ''), ac.get('flight_icao', ''), ac.get('lng'), ac.get('lat'), ac.get('alt', 0), spd_ms, ac.get('dir', 0), 'AirLabs')
            except Exception as e:
                log_api_call("AirLabs", url_al, f"ERROR: {str(e)}")
                pass

        if self.config.get("aviationstack_enabled") and self.config.get("aviationstack_key"):
            url_av = f"http://api.aviationstack.com/v1/flights?access_key={self.config['aviationstack_key']}&flight_status=active"
            try:
                res_av = requests.get(url_av, timeout=10)
                log_api_call("AviationStack", url_av, res_av.status_code) 
                self.api_called.emit("aviationstack")
                if res_av.status_code == 200:
                    for ac in res_av.json().get('data', []):
                        live = ac.get('live')
                        if live and not ac.get('live', {}).get('is_ground', True):
                            spd_kmh = live.get('speed_horizontal', 0)
                            spd_ms = spd_kmh / 3.6 if isinstance(spd_kmh, (int, float)) else 0
                            add_or_update_plane('', ac.get('flight', {}).get('icao', ''), live.get('longitude'), live.get('latitude'), live.get('altitude', 0), spd_ms, live.get('direction', 0), 'AviationStack')
            except Exception as e:
                log_api_call("AviationStack", url_av, f"ERROR: {str(e)}")
                pass

        final_planes = []
        for p in planes_dict.values():
            p['source'] = ' + '.join(p['sources_set'])
            del p['sources_set'] 
            final_planes.append(p)

        self.data_fetched.emit(final_planes)

class FlightRadarApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hệ Thống Theo Dõi Hàng Không (Phiên bản Siêu Tốc)")
        self.resize(1400, 850)
        
        self.config = load_config()
        self.loader_thread = None

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.browser = QWebEngineView()
        self.browser.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        self.browser.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        
        self.init_map()
        main_layout.addWidget(self.browser, stretch=4)

        self.sidebar_scroll = QScrollArea()
        self.sidebar_scroll.setWidgetResizable(True)
        self.sidebar_scroll.setMinimumWidth(350)
        self.sidebar_scroll.setStyleSheet("QScrollArea { border: none; background-color: #2c3e50; }")
        
        info_panel = QFrame()
        info_panel.setStyleSheet("background-color: transparent; color: white;")
        info_layout = QVBoxLayout(info_panel)
        info_layout.setContentsMargins(10, 10, 10, 10)
        
        title_label = QLabel("<b>TRẠM KIỂM SOÁT KHÔNG LƯU</b>")
        title_label.setStyleSheet("font-size: 16px; margin-bottom: 5px;")
        
        settings_btn = QPushButton("⚙️ Cài Đặt API Trực Tuyến")
        settings_btn.setStyleSheet("background-color: #e67e22; color: white; padding: 8px; border-radius: 4px;")
        settings_btn.clicked.connect(self.open_settings)
        
        file_status_group = QFrame()
        file_status_group.setStyleSheet("background-color: #34495e; border-radius: 4px; padding: 5px;")
        file_status_layout = QVBoxLayout(file_status_group)
        file_status_layout.setContentsMargins(5, 5, 5, 5)
        
        file_title = QLabel("<b>Cho phép nạp các Lớp Dữ liệu (Checkboxes):</b>")
        file_title.setStyleSheet("font-size: 12px; margin-bottom: 2px;")
        file_status_layout.addWidget(file_title)
        
        inner_scroll_area = QScrollArea()
        inner_scroll_area.setWidgetResizable(True)
        inner_scroll_area.setMaximumHeight(180) 
        inner_scroll_area.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background-color: transparent;")
        scroll_content_layout = QVBoxLayout(scroll_content)
        scroll_content_layout.setContentsMargins(0, 0, 0, 0)
        scroll_content_layout.setSpacing(5)

        self.file_checkboxes = {}
        saved_selections = self.config.get("selected_files", {})
        
        for f in TARGET_FILES:
            cb = QCheckBox(f"⏳ {f}")
            cb.setChecked(saved_selections.get(f, True))
            cb.setStyleSheet("color: #bdc3c7; font-size: 11px;")
            # Nô tài nối thẳng hành động Click với lệnh Lưu file JSON ngay lập tức
            cb.clicked.connect(self.save_checkbox_states)
            scroll_content_layout.addWidget(cb)
            self.file_checkboxes[f] = cb

        inner_scroll_area.setWidget(scroll_content)
        file_status_layout.addWidget(inner_scroll_area)

        self.btn_load_data = QPushButton("📂 Phân tích thư mục Data")
        self.btn_load_data.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold; padding: 8px; border-radius: 4px; margin-top: 5px;")
        self.btn_load_data.clicked.connect(self.load_modern_data)

        self.btn_load_cache = QPushButton("⚡ Nạp nhanh từ Lịch sử (Cache)")
        self.btn_load_cache.setStyleSheet("background-color: #8e44ad; color: white; font-weight: bold; padding: 8px; border-radius: 4px; margin-top: 5px;")
        self.btn_load_cache.clicked.connect(self.load_from_cache)
        
        self.csv_progress = QProgressBar()
        self.csv_progress.setValue(0)
        self.csv_progress.hide()
        
        self.csv_status_label = QLabel("Tích chọn file và ấn Nạp dữ liệu.")
        self.csv_status_label.setStyleSheet("color: #bdc3c7; font-size: 11px;")
        self.csv_status_label.setWordWrap(True)
        
        self.status_label = QLabel("Trạng thái Radar: Đang chờ tải bản đồ...")
        self.count_label = QLabel("Số máy bay: 0")
        
        self.usage_label = QLabel()
        self.usage_label.setStyleSheet("font-size: 13px; color: #bdc3c7; background-color: #34495e; padding: 8px;")
        self.update_usage_label()
        
        legend = QLabel(
            "<br><b>CHÚ THÍCH NGUỒN RADAR:</b><br>"
            "🔴 OpenSky<br>🔵 Airplanes.live<br>🟢 ADSB.fi<br>"
            "🟠 AirLabs<br>🟡 AviationStack<br>🟣 Nguồn gộp"
        )
        legend.setStyleSheet("font-size: 12px; line-height: 1.5;")

        info_layout.addWidget(title_label)
        info_layout.addWidget(settings_btn)
        info_layout.addWidget(QLabel("<hr>"))
        info_layout.addWidget(file_status_group)
        info_layout.addWidget(self.btn_load_data)
        info_layout.addWidget(self.btn_load_cache)
        info_layout.addWidget(self.csv_progress)
        info_layout.addWidget(self.csv_status_label)
        info_layout.addWidget(QLabel("<hr>"))
        info_layout.addWidget(self.status_label)
        info_layout.addWidget(self.count_label)
        info_layout.addWidget(QLabel("<hr>"))
        info_layout.addWidget(self.usage_label)
        info_layout.addWidget(legend)
        info_layout.addStretch()

        self.sidebar_scroll.setWidget(info_panel)
        main_layout.addWidget(self.sidebar_scroll, stretch=1) 

        self.update_file_status_ui(self.config.get("last_file_status", {}))

        self.timer = QTimer()
        self.timer.timeout.connect(self.fetch_flight_data)
        self.timer.start(10000)
        
        self.browser.loadFinished.connect(self.on_map_loaded)

    def on_map_loaded(self, ok):
        if ok:
            # Tuân lệnh bệ hạ: Tự động khởi chạy quá trình nạp dữ liệu Cache theo các Checkbox đã lưu 
            self.load_from_cache(auto_start=True)
            self.fetch_flight_data()

    def open_settings(self):
        dialog = ApiSettingsDialog(self.config, self)
        if dialog.exec():
            self.config = load_config()
            self.update_usage_label()
            self.fetch_flight_data()

    def get_selected_files(self):
        enabled_files = []
        status_dict = {}
        for f, cb in self.file_checkboxes.items():
            is_checked = cb.isChecked()
            status_dict[f] = is_checked
            if is_checked:
                enabled_files.append(f)
        
        self.config["selected_files"] = status_dict
        save_config(self.config)
        return enabled_files

    def save_checkbox_states(self):
        """Hàm lưu ngay trạng thái Tick/Bỏ Tick vào file radar_cache.json"""
        status_dict = {}
        for f, cb in self.file_checkboxes.items():
            status_dict[f] = cb.isChecked()
        self.config["selected_files"] = status_dict
        save_config(self.config)

    def load_modern_data(self):
        enabled_files = self.get_selected_files()
        
        default_dir = self.config.get("last_csv_folder", "")
        if not default_dir or not os.path.exists(default_dir):
            default_dir = os.path.join(os.getcwd(), 'data')
            if not os.path.exists(default_dir):
                default_dir = os.getcwd()
            
        folder_path = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa tệp Data", default_dir)
        if folder_path:
            self.config["last_csv_folder"] = folder_path
            save_config(self.config)
            
            self.btn_load_data.setEnabled(False)
            self.btn_load_cache.setEnabled(False)
            self.csv_progress.show()
            self.csv_progress.setValue(0)
            
            for f, cb in self.file_checkboxes.items():
                if f in enabled_files:
                    cb.setText(f"⏳ {f}")
                    cb.setStyleSheet("color: #f39c12; font-size: 11px;")
                else:
                    cb.setText(f"⏸️ {f} (Bỏ qua)")
                    cb.setStyleSheet("color: #7f8c8d; font-size: 11px;")

            self.loader_thread = ModernDataLoaderThread(folder_path, enabled_files)
            self.loader_thread.progress_update.connect(self.update_csv_progress)
            self.loader_thread.local_map_ready.connect(self.inject_local_map)
            self.loader_thread.csv_data_ready.connect(self.inject_csv_to_map)
            self.loader_thread.file_status_ready.connect(self.update_file_status_ui)
            self.loader_thread.error_occurred.connect(lambda err: QMessageBox.critical(self, "Lỗi", err))
            self.loader_thread.start()

    # Nô tài bổ sung tham số auto_start để tự chạy ngầm khi mở app
    def load_from_cache(self, auto_start=False):
        enabled_files = self.get_selected_files()
        last_folder = self.config.get("last_csv_folder", "")
        
        if 'VNtinhthanh34.geojson' in enabled_files:
            default_geojson = find_file(last_folder if last_folder else os.getcwd(), 'VNtinhthanh34.geojson')
            if default_geojson:
                self.inject_local_map(os.path.abspath(default_geojson))
        else:
            self.browser.page().runJavaScript("if (typeof vnGeoJsonLayer !== 'undefined') vnGeoJsonLayer.clearLayers();")

        cache_path = os.path.abspath(CACHE_FILE)
        if os.path.exists(cache_path):
            self.csv_status_label.setText("Đang cắt lọc dữ liệu từ Lịch sử (Cache)...")
            
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if 'airports.csv' not in enabled_files and 'airports-extended.dat' not in enabled_files:
                    data['airports'] = []
                if 'navaids.csv' not in enabled_files and 'nav.dat' not in enabled_files and 'carrier_nav.dat' not in enabled_files:
                    data['navaids'] = []
                if 'runways.csv' not in enabled_files:
                    data['runways'] = []
                if 'router.csv' not in enabled_files and 'Airline Dataset Updated - v2.csv' not in enabled_files:
                    data['routes'] = []
                if 'fix.dat' not in enabled_files and 'poi.dat' not in enabled_files:
                    data['fg_fixes'] = []
                if 'awy.dat' not in enabled_files:
                    data['fg_airways'] = []

                temp_cache = os.path.abspath(TEMP_CACHE_FILE)
                with open(temp_cache, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False)
                
                self.inject_csv_to_map(temp_cache)
                
                fake_status = {}
                for f in TARGET_FILES:
                    fake_status[f] = True if f in enabled_files else False
                self.update_file_status_ui(fake_status)
                
            except Exception as e:
                QMessageBox.warning(self, "Lỗi Cache", f"Lỗi đọc Lịch sử: {e}")
        else:
            # Ẩn thông báo nếu đang chạy tự động ở lần khởi động đầu tiên
            if not auto_start:
                QMessageBox.warning(self, "Chưa có Lịch sử", f"Không tìm thấy tệp {CACHE_FILE}. Xin bệ hạ hãy Phân tích thư mục Data ít nhất một lần!")

    def update_csv_progress(self, msg, value):
        self.csv_status_label.setText(msg)
        self.csv_progress.setValue(value)

    def update_file_status_ui(self, status_dict):
        if not status_dict: return
        for f, loaded in status_dict.items():
            if f in self.file_checkboxes:
                cb = self.file_checkboxes[f]
                if not self.config.get("selected_files", {}).get(f, True):
                    cb.setText(f"⏸️ {f} (Đã bỏ qua)")
                    cb.setStyleSheet("color: #7f8c8d; font-size: 11px;")
                elif loaded:
                    cb.setText(f"✅ {f}")
                    cb.setStyleSheet("color: #2ecc71; font-size: 11px;")
                else:
                    cb.setText(f"❌ {f}")
                    cb.setStyleSheet("color: #e74c3c; font-size: 11px;")
        
        self.config["last_file_status"] = status_dict
        save_config(self.config)

    def inject_local_map(self, file_path):
        file_url = QUrl.fromLocalFile(file_path).toString()
        js_code = f"""
        fetch('{file_url}')
            .then(r => r.json())
            .then(data => loadLocalGeoJson(data))
            .catch(e => console.error("Lỗi nạp GeoJSON Bản đồ:", e));
        """
        self.browser.page().runJavaScript(js_code)

    def inject_csv_to_map(self, file_path):
        self.btn_load_data.setEnabled(True)
        self.btn_load_cache.setEnabled(True)
        self.csv_progress.hide()
        self.csv_status_label.setText("✅ Tải dữ liệu thành công. Hãy tích bật Lớp Bản đồ (Góc trên trái) để xem!")
        
        file_url = QUrl.fromLocalFile(file_path).toString()
        js_code = f"""
        fetch('{file_url}')
            .then(r => r.json())
            .then(data => renderCsvData(data))
            .catch(e => console.error("Lỗi nạp CSDL CSV/DAT:", e));
        """
        self.browser.page().runJavaScript(js_code)

    def init_map(self):
        lat = self.config.get("map_lat", 19.9033)
        lon = self.config.get("map_lon", 105.4683)
        zoom = self.config.get("map_zoom", 7)

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8" />
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <style>
                body, html {{ margin: 0; padding: 0; height: 100%; background: #1a1a1a;}}
                #map {{ height: 100%; width: 100%; }}
                .plane-icon {{
                    text-align: center; font-size: 24px; line-height: 24px;
                    text-shadow: 1px 1px 2px black; transition: transform 0.5s linear;
                }}
                .aero-label {{
                    background: transparent; border: none; box-shadow: none;
                    color: #ecf0f1; font-weight: bold; font-size: 11px; text-shadow: 1px 1px 2px black;
                }}
            </style>
        </head>
        <body>
            <div id="map"></div>
            <script>
                var map = L.map('map', {{zoomControl: false, preferCanvas: true}}).setView([{lat}, {lon}], {zoom});
                L.control.zoom({{position: 'topright'}}).addTo(map);

                var lightMap = L.tileLayer('https://{{s}}.basemaps.cartocdn.com/rastertiles/voyager/{{z}}/{{x}}/{{y}}{{r}}.png');
                var darkMap = L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png').addTo(map);
                var baseMaps = {{ "Chế độ Sáng": lightMap, "Chế độ Tối": darkMap }};
                
                var vnGeoJsonLayer = L.layerGroup().addTo(map);
                var csvAirportsLayer = L.layerGroup().addTo(map);
                var csvNavaidsLayer = L.layerGroup(); 
                var csvRunwaysLayer = L.layerGroup();
                var csvRoutesLayer = L.layerGroup();
                var fgFixesLayer = L.layerGroup();
                var fgAirwaysLayer = L.layerGroup();
                
                var overlayMaps = {{ 
                    "🗺️ Bản đồ Tỉnh thành (GeoJSON)": vnGeoJsonLayer,
                    "🛬 Sân bay (Pandas)": csvAirportsLayer,
                    "📡 Đài dẫn đường (P/FG)": csvNavaidsLayer,
                    "🛣️ Đường băng (Pandas)": csvRunwaysLayer,
                    "✈️ Tuyến bay Thương mại": csvRoutesLayer,
                    "🛫 Đường bay AWY (Cực nặng)": fgAirwaysLayer,
                    "📍 Điểm báo cáo Fix (Cực nặng)": fgFixesLayer
                }};

                L.control.layers(baseMaps, overlayMaps, {{position: 'topleft'}}).addTo(map);
                var planeMarkers = {{}};

                function loadLocalGeoJson(data) {{
                    vnGeoJsonLayer.clearLayers();
                    L.geoJSON(data, {{
                        style: function (feature) {{
                            return {{ color: '#e67e22', weight: 1.5, fillColor: '#2c3e50', fillOpacity: 0.3, dashArray: '4' }};
                        }},
                        onEachFeature: function(feature, layer) {{
                            if (feature.properties) {{
                                var name = feature.properties.Name || feature.properties.name || feature.properties.Ten || feature.properties.TEN_TINH || "";
                                if (name) {{
                                    layer.bindTooltip(name, {{className: 'aero-label', direction: 'center'}});
                                }}
                            }}
                        }}
                    }}).addTo(vnGeoJsonLayer);
                }}

                function renderCsvData(data) {{
                    csvAirportsLayer.clearLayers();
                    csvNavaidsLayer.clearLayers();
                    csvRunwaysLayer.clearLayers();
                    csvRoutesLayer.clearLayers();
                    fgFixesLayer.clearLayers();
                    fgAirwaysLayer.clearLayers();

                    if(data.airports) {{
                        data.airports.forEach(function(apt) {{
                            var color = '#e74c3c'; 
                            var radius = 4;
                            if(apt.type === 'medium_airport') {{ color = '#f1c40f'; radius = 3; }}
                            var circle = L.circleMarker([apt.lat, apt.lon], {{radius: radius, color: color, weight: 1, fillOpacity: 0.8}});
                            var popupHTML = `<b>${{apt.ident}} - ${{apt.name}}</b><br>Quốc gia: ${{apt.country}}<br>Loại: ${{apt.type}}<br>Cao độ: ${{apt.elev}} ft<hr><b>Tần số:</b><br>${{apt.freqs}}`;
                            circle.bindPopup(popupHTML);
                            csvAirportsLayer.addLayer(circle);
                        }});
                    }}

                    if(data.navaids) {{
                        data.navaids.forEach(function(nav) {{
                            var circle = L.circleMarker([nav.lat, nav.lon], {{radius: 2, color: '#2ecc71', weight: 2, fillOpacity: 0.5}});
                            circle.bindPopup(`<b>${{nav.info}}</b>`);
                            csvNavaidsLayer.addLayer(circle);
                        }});
                    }}

                    if(data.runways) {{
                        data.runways.forEach(function(rwy) {{
                            var polyline = L.polyline(rwy.coords, {{color: '#9b59b6', weight: 4, opacity: 0.8}});
                            polyline.bindPopup(`<b>Sân bay: ${{rwy.apt}}</b><br>Đường băng: ${{rwy.le_ident}} / ${{rwy.he_ident}}<br>Bề mặt: ${{rwy.surface}}`);
                            csvRunwaysLayer.addLayer(polyline);
                        }});
                    }}

                    if(data.routes) {{
                        data.routes.forEach(function(rte) {{
                            var routeColor = rte.color ? rte.color : '#3498db';
                            var polyline = L.polyline(rte.coords, {{color: routeColor, weight: 1.5, opacity: 0.6, dashArray: '5, 5'}});
                            if(rte.info) polyline.bindPopup(`<b>${{rte.info}}</b>`);
                            csvRoutesLayer.addLayer(polyline);
                        }});
                    }}

                    if(data.fg_fixes) {{
                        data.fg_fixes.forEach(function(fix) {{
                            var circle = L.circleMarker([fix.lat, fix.lon], {{radius: 1.5, color: '#f39c12', weight: 1, fillOpacity: 1}});
                            circle.bindPopup(`<b>Fix: ${{fix.name}}</b>`);
                            fgFixesLayer.addLayer(circle);
                        }});
                    }}

                    if(data.fg_airways) {{
                        data.fg_airways.forEach(function(awy) {{
                            var polyline = L.polyline(awy.coords, {{color: '#8e44ad', weight: 1, opacity: 0.3}});
                            polyline.bindPopup(`<b>Đường bay AWY: ${{awy.name}}</b>`);
                            fgAirwaysLayer.addLayer(polyline);
                        }});
                    }}
                }}

                function updatePlanes(planes) {{
                    if (typeof map === 'undefined') return;
                    var currentIcaos = new Set();
                    planes.forEach(function(p) {{
                        currentIcaos.add(p.icao);
                        var latlng = [p.lat, p.lon];
                        var planeColor = '#e74c3c'; 
                        if (p.source.includes('+')) planeColor = '#9b59b6';
                        else if (p.source === 'Airplanes.live') planeColor = '#3498db';
                        else if (p.source === 'ADSB.fi') planeColor = '#2ecc71';
                        else if (p.source === 'AirLabs') planeColor = '#e67e22';
                        else if (p.source === 'AviationStack') planeColor = '#f1c40f';
                        
                        var rotation = p.track - 45;
                        var iconHtml = `<div class="plane-icon" style="transform: rotate(${{rotation}}deg); color: ${{planeColor}};">✈</div>`;
                        var customIcon = L.divIcon({{ className: 'dummy', html: iconHtml, iconSize: [24, 24], iconAnchor: [12, 12] }});

                        var popupContent = `<b>${{p.callsign}}</b><br>ICAO: ${{p.icao.toUpperCase()}}<br>Cao: ${{Math.round(p.alt)}}m<br>Tốc độ: ${{Math.round(p.spd * 3.6)}}km/h<br>Nguồn: ${{p.source}}`;

                        if (planeMarkers[p.icao]) {{
                            planeMarkers[p.icao].setLatLng(latlng);
                            planeMarkers[p.icao].setIcon(customIcon);
                            planeMarkers[p.icao].getPopup().setContent(popupContent);
                        }} else {{
                            var marker = L.marker(latlng, {{icon: customIcon}}).addTo(map);
                            marker.bindPopup(popupContent);
                            planeMarkers[p.icao] = marker;
                        }}
                    }});

                    for (var icao in planeMarkers) {{
                        if (!currentIcaos.has(icao)) {{
                            map.removeLayer(planeMarkers[icao]);
                            delete planeMarkers[icao];
                        }}
                    }}
                }}
            </script>
        </body>
        </html>
        """
        base_url = QUrl.fromLocalFile(os.path.abspath(os.getcwd()) + "/")
        self.browser.setHtml(html_content, base_url)

    def fetch_flight_data(self):
        self.status_label.setText("Trạng thái: Đang quét dữ liệu từ các vệ tinh...")
        self.worker = DataFetcher(self.config)
        self.worker.data_fetched.connect(self.on_data_ready)
        self.worker.api_called.connect(self.on_api_called)
        self.worker.start()
        
        js_get_state = "(typeof map !== 'undefined') ? JSON.stringify({lat: map.getCenter().lat, lon: map.getCenter().lng, zoom: map.getZoom()}) : ''"
        self.browser.page().runJavaScript(js_get_state, self.save_map_state)

    def save_map_state(self, state_str):
        if state_str:
            try:
                state = json.loads(state_str)
                self.config['map_lat'] = state['lat']
                self.config['map_lon'] = state['lon']
                self.config['map_zoom'] = state['zoom']
                save_config(self.config)
            except: pass

    def on_api_called(self, api_name):
        key = f"{api_name}_calls"
        self.config[key] = self.config.get(key, 0) + 1
        save_config(self.config)
        self.update_usage_label()
        
    def update_usage_label(self):
        os_calls = self.config.get('opensky_calls', 0)
        al_calls = self.config.get('airlabs_calls', 0)
        av_calls = self.config.get('aviationstack_calls', 0)
        self.usage_label.setText(
            f"<b>📊 Thống kê Token:</b><br>"
            f"• OpenSky: {os_calls} lượt<br>"
            f"• AirLabs: {al_calls} / 1000<br>"
            f"• AviationStack: {av_calls} / 100"
        )

    def on_data_ready(self, planes):
        self.status_label.setText("Trạng thái: Radar hoạt động ổn định!")
        self.count_label.setText(f"Số máy bay (Khu vực VN & Lân cận): {len(planes)}")
        js_code = f"if (typeof updatePlanes !== 'undefined') updatePlanes({json.dumps(planes)});"
        self.browser.page().runJavaScript(js_code)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = FlightRadarApp()
    window.show()
    sys.exit(app.exec())