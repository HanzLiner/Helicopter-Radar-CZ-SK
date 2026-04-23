import disnake
from disnake.ext import tasks, commands
import aiohttp
import datetime
import asyncio
import time
import os              # Důležité pro čtení systémových proměnných
import unicodedata
import math
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
from dotenv import load_dotenv  # Knihovna pro načtení .env

# --- NAČTENÍ KONFIGURACE ---
load_dotenv() # Tohle "aktivuje" tvůj .env soubor

# --- POMOCNÁ FUNKCE PRO FILTROVÁNÍ SÍTĚ ---
def je_to_nas_vrtulnik(hex_stroj, letadlo_data, source_name):
    if hex_stroj not in FLOTILA:
        return False

    vrtulnik_z_flotily = FLOTILA[hex_stroj]
    pravidlo = vrtulnik_z_flotily.get("Sit", "MIX")
    
    if vrtulnik_z_flotily.get("JenRapid") and source_name != "RapidAPI":
        return False

    if pravidlo == "ADSB":
        return bool(letadlo_data.get("lat") and letadlo_data.get("lon"))

    if pravidlo == "MLAT":
        return True

    return True

# --- 1. KONFIGURACE ---
TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))
GUILD_ID = int(os.getenv("GUILD_ID"))

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
RAPIDAPI_HOST = "adsbexchange-com1.p.rapidapi.com"

LAT_CZ = 49.9594
LON_CZ = 14.0576
DIST_NM = 250 

MY_USER_AGENT = "HelicopterRadar_Ultimate/1.0 (contact: veidenthaler.jan@seznam.cz)"

# --- 2. IMPORTY EXTERNÍCH SOUBORŮ ---
try:
    from Flotila import FLOTILA 
    print("✅ Soubor Flotila.py byl úspěšně načten.")
except ImportError:
    print("❌ CHYBA: Soubor Flotila.py nebyl nalezen!")
    FLOTILA = {}

try:
    from Mista import MISTA
    print("✅ Soubor Mista.py byl úspěšně načten.")
except ImportError:
    print("❌ CHYBA: Soubor Mista.py nebyl nalezen!")
    MISTA = {}

geolocator = Nominatim(user_agent=MY_USER_AGENT)

# --- 3. TŘÍDA BOTA ---
class HRBot(commands.InteractionBot):
    def __init__(self):
        intents = disnake.Intents.default()
        intents.presences = True
        intents.members = True
        intents.message_content = True
        
        super().__init__(intents=intents, test_guilds=[GUILD_ID])
        
        self.active_flights = {} 
        self.start_time = time.time()
        self.stats = {
            "ADSB.lol": {"status": "⏳", "last": "N/A", "count": 0},
            "Airplanes": {"status": "⏳", "last": "N/A", "count": 0},
            "RapidAPI": {"status": "⏳", "last": "N/A", "count": 0}
        }
        self.lock = asyncio.Lock()

    async def on_ready(self):
        await self.change_presence(
            activity=disnake.Activity(type=disnake.ActivityType.watching, name="Hybridní Radar 🚁"),
            status=disnake.Status.online
        )
        
        if not self.global_task.is_running():
            self.global_task.start()
        if not self.airplanes_task.is_running():
            self.airplanes_task.start()
        if not self.rapid_local_task.is_running():
            self.rapid_local_task.start()
        if not self.cleanup_task.is_running():
            self.cleanup_task.start()
            
        print(f"✅ RADAR SYSTÉM INICIALIZOVÁN!")
        self.draw_terminal()

    # --- POMOCNÁ METODA PRO PUSH OZNÁMENÍ ---
    async def send_push_notification(self, text):
        channel = self.get_channel(CHANNEL_ID)
        if channel:
            try:
                # Odeslání zprávy (vyvolá push na mobilu)
                msg = await channel.send(text)
                # Počkáme 1 sekundu a smažeme
                await asyncio.sleep(1)
                await msg.delete()
            except Exception as e:
                print(f"Chyba při odesílání push: {e}")

    def safe_float(self, val):
        try:
            return float(val) if val is not None else 0.0
        except (ValueError, TypeError):
            return 0.0

    def get_uptime(self):
        delta = int(time.time() - self.start_time)
        return str(datetime.timedelta(seconds=delta)).split('.')[0]

    def draw_terminal(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        W = 66
        CLR = {
            "RESET": "\033[0m", 
            "BOLD": "\033[1m", 
            "BLUE": "\033[94m", 
            "CYAN": "\033[96m", 
            "GREEN": "\033[92m", 
            "YELLOW": "\033[93m", 
            "RED": "\033[91m", 
            "MAGENTA": "\033[95m"
        }
        
        def get_vis_w(text):
            clean = text
            for c in CLR.values():
                clean = clean.replace(c, "")
            return sum(2 if unicodedata.east_asian_width(c) in ('W', 'F') or c in "🛰️✅🌍🏁🚁📍📊🗺️🌐🔍🟢🔴📡⏱️📝⚠️❌⌛🕒─╟✈️📦" else 1 for c in clean)

        def p_row(txt):
            v_w = get_vis_w(txt)
            print(f"║ {txt}{' ' * max(0, W - 4 - v_w)} ║")
        
        start_cas = datetime.datetime.fromtimestamp(self.start_time).strftime('%H:%M:%S')
        print(f"╔{'═' * (W-2)}╗")
        print(f"║ {CLR['BOLD'] + '🛰️  HYBRID RADAR (ULTIMATE 3-SOURCE)'.center(W-4) + CLR['RESET']} ║")
        print(f"╠{'═' * (W-2)}╣")
        
        p_row(f"ZAPNUTO: {CLR['CYAN']}{start_cas}{CLR['RESET']} | UPTIME: {CLR['CYAN']}{self.get_uptime()}{CLR['RESET']}")
        
        if self.is_ready():
            g_name = self.get_guild(GUILD_ID).name if self.get_guild(GUILD_ID) else '?'
            lat_str = f"{round(self.latency * 1000)}ms" if not math.isnan(self.latency) else "..."
            p_row(f"🤖 DISCORD: {CLR['GREEN']}✅ ONLINE{CLR['RESET']} | {CLR['MAGENTA']}{g_name}{CLR['RESET']}")
            p_row(f"📡 LATENCE: {CLR['CYAN']}{lat_str}{CLR['RESET']}")
            p_row(f"📦 DATABÁZE: {CLR['YELLOW']}{len(FLOTILA)}{CLR['RESET']} strojů | {CLR['YELLOW']}{len(MISTA)}{CLR['RESET']} míst")
        
        print(f"╠{'═' * (W-2)}╣")
        
        for key, name in [("ADSB.lol", "🌍 ADSB.lol (20s)"), ("Airplanes", "✈️ AIR.live (20s)"), ("RapidAPI", "🇨🇿 RapidAPI (5min)")]:
            s = self.stats[key]
            st = f"{CLR['GREEN']}✅{CLR['RESET']}" if s["status"] == "✅" else f"{CLR['RED']}❌{CLR['RESET']}"
            p_row(f"{name}: {st} [{s['last']}] | Obnoveno: {s['count']}x")
        
        print(f"╠{'═' * (W-2)}╣")
        print(f"║ {CLR['BOLD']}AKTIVNÍ FLOTILA (Celkem: {len(self.active_flights)}){CLR['RESET']}{' ' * (W-32)} ║")
        print(f"╟{'─' * (W-2)}╢")
        
        if self.active_flights:
            for icao, f in self.active_flights.items():
                stroj = FLOTILA.get(icao, {"Reg": "???"})
                if f['src'] == "ADSB.lol":
                    z_c, z_n = CLR['BLUE'], "LOL"
                elif f['src'] == "Airplanes":
                    z_c, z_n = CLR['CYAN'], "AIR"
                else:
                    z_c, z_n = CLR['YELLOW'], "Rapid"
                
                sec = int(time.time() - f['last_seen'])
                c_str = f"{sec}s" if sec < 60 else f"{sec // 60}min"
                p_row(f"🚁 {CLR['BOLD']}{stroj['Reg']:7}{CLR['RESET']} | Zdroj: {z_c}{z_n:5}{CLR['RESET']} | {CLR['CYAN']}{c_str:>4}{CLR['RESET']} zpět")
        else:
            p_row(f"{CLR['YELLOW']}V dosahu aktuálně není žádný stroj z tvé flotily.{CLR['RESET']}")
            
        print(f"╚{'═' * (W-2)}╝")

    @tasks.loop(seconds=20)
    async def global_task(self):
        hex_list = ",".join(FLOTILA.keys())
        async with aiohttp.ClientSession(headers={'User-Agent': MY_USER_AGENT}) as session:
            try:
                async with session.get(f"https://api.adsb.lol/v2/icao/{hex_list}", timeout=10) as r:
                    if r.status == 200:
                        data = await r.json()
                        await self.process_aircraft_data(data.get("ac", []), "ADSB.lol")
                        self.stats["ADSB.lol"].update({"status": "✅", "last": datetime.datetime.now().strftime('%H:%M:%S')})
                        self.stats["ADSB.lol"]["count"] += 1
            except:
                self.stats["ADSB.lol"]["status"] = "❌"
        self.draw_terminal()

    @tasks.loop(seconds=20)
    async def airplanes_task(self):
        hex_list = ",".join(FLOTILA.keys())
        headers = {"User-Agent": MY_USER_AGENT, "Accept": "application/json"}
        async with aiohttp.ClientSession(headers=headers) as session:
            try:
                url = f"https://api.airplanes.live/v2/icao/{hex_list}"
                async with session.get(url, timeout=10) as r:
                    if r.status == 200:
                        data = await r.json()
                        await self.process_aircraft_data(data.get("ac", []), "Airplanes")
                        self.stats["Airplanes"].update({"status": "✅", "last": datetime.datetime.now().strftime('%H:%M:%S')})
                        self.stats["Airplanes"]["count"] += 1
                    else:
                        self.stats["Airplanes"]["status"] = f"❌ {r.status}"
            except Exception as e:
                self.stats["Airplanes"]["status"] = "❌"
        self.draw_terminal()

    @tasks.loop(minutes=5)
    async def rapid_local_task(self):
        async with aiohttp.ClientSession(headers={'User-Agent': MY_USER_AGENT}) as session:
            try:
                headers = {"X-RapidAPI-Key": RAPIDAPI_KEY, "X-RapidAPI-Host": RAPIDAPI_HOST}
                url = f"https://{RAPIDAPI_HOST}/v2/lat/{LAT_CZ}/lon/{LON_CZ}/dist/{DIST_NM}/"
                async with session.get(url, headers=headers, timeout=12) as r:
                    if r.status == 200:
                        data = await r.json()
                        cz_matches = [ac for ac in data.get("ac", []) if str(ac.get("hex","")).upper() in FLOTILA]
                        await self.process_aircraft_data(cz_matches, "RapidAPI")
                        self.stats["RapidAPI"].update({"status": "✅", "last": datetime.datetime.now().strftime('%H:%M:%S')})
                        self.stats["RapidAPI"]["count"] += 1
            except:
                self.stats["RapidAPI"]["status"] = "❌"
        self.draw_terminal()

    async def get_smart_location(self, lat, lon):
        if not lat or lat == 0: return "Neznámá poloha"
        for m_name, m_data in MISTA.items():
            m_lat, m_lon = m_data[0], m_data[1]
            m_radius = m_data[2] if len(m_data) > 2 else 200
            vzdalenost_m = geodesic((lat, lon), (m_lat, m_lon)).meters
            if vzdalenost_m <= m_radius: return m_name
        try:
            loop = asyncio.get_event_loop()
            loc = await loop.run_in_executor(None, lambda: geolocator.reverse((lat, lon), timeout=3, language="cs"))
            if loc:
                a = loc.raw.get('address', {})
                city = a.get('city', a.get('town', a.get('village', a.get('county', ''))))
                road = a.get('road', '')
                return f"{city}, {road}".strip(", ")
        except: pass
        return "Neznámé místo"

    async def process_aircraft_data(self, ac_list, source_name):
        async with self.lock:
            channel = self.get_channel(CHANNEL_ID)
            if not channel: return
                
            for ac in ac_list:
                icao = str(ac.get("hex") or ac.get("icao") or "").upper().strip()
                if not je_to_nas_vrtulnik(icao, ac, source_name):
                    continue
                
                sig = "MLAT" if ac.get("mlat") else "ADS-B"
                lat, lon = self.safe_float(ac.get("lat")), self.safe_float(ac.get("lon"))
                
                if icao in self.active_flights:
                    f = self.active_flights[icao]
                    f["last_seen"] = time.time()
                    # Priority zdroje
                    if source_name == "ADSB.lol": f["src"] = "ADSB.lol"
                    elif source_name == "Airplanes" and f["src"] != "ADSB.lol": f["src"] = "Airplanes"
                    elif source_name == "RapidAPI" and f["src"] not in ["ADSB.lol", "Airplanes"]: f["src"] = "RapidAPI"
                    
                    if lat != 0:
                        curr_pos = (lat, lon)
                        dist = geodesic(f["last_pos"], curr_pos).kilometers
                        if 0.01 < dist < 10: f["total_dist"] += dist
                        f["last_pos"] = curr_pos
                        if int(time.time()) % 60 < 20:
                            f["curr_address"] = await self.get_smart_location(lat, lon)
                    
                    alt = round(self.safe_float(ac.get('alt_baro')) * 0.3048)
                    gs = round(self.safe_float(ac.get('gs')) * 1.852)
                    if alt > 0: f["max_alt"] = max(f["max_alt"], alt)
                    if gs > 0: f["max_gs"] = max(f["max_gs"], gs)
                    
                    if f["msg_id"] and f["msg_id"] != "PENDING":
                        try:
                            msg = await channel.fetch_message(f["msg_id"])
                            await msg.edit(embed=await self.create_embed(icao, ac, sig, "AKTIVNÍ MISE"))
                        except: pass
                            
                elif lat != 0 or sig == "MLAT":
                    stroj = FLOTILA.get(icao, {"Reg": "???"})
                    # --- PUSH NOTIFIKACE (START) ---
                    asyncio.create_task(self.send_push_notification(f"✅ **{stroj['Reg']}** se právě přihlásil do radaru! ✅"))
                    
                    self.active_flights[icao] = {"msg_id": "PENDING", "src": source_name, "last_seen": time.time()}
                    addr = await self.get_smart_location(lat, lon)
                    self.active_flights[icao] = {
                        "start_pos": (lat, lon), "start_address": addr,
                        "published_at": datetime.datetime.now().strftime('%H:%M:%S'),
                        "sig": sig, "src": source_name, "last_pos": (lat, lon),
                        "total_dist": 0.0,
                        "max_alt": round(self.safe_float(ac.get('alt_baro')) * 0.3048),
                        "max_gs": round(self.safe_float(ac.get('gs')) * 1.852),
                        "curr_address": addr, "last_seen": time.time(), "msg_id": None,
                        "saved_callsign": ac.get("flight", "---").strip(),
                        "saved_squawk": ac.get("squawk", "---")
                    }
                    embed = await self.create_embed(icao, ac, sig, "AKTIVNÍ MISE")
                    msg = await channel.send(embed=embed)
                    self.active_flights[icao]["msg_id"] = msg.id

    @tasks.loop(seconds=30)
    async def cleanup_task(self):
        channel = self.get_channel(CHANNEL_ID)
        now_ts = time.time()
        for icao in list(self.active_flights.keys()):
            f = self.active_flights[icao]
            sig = f.get("sig", "ADS-B")
            limit = 60 if sig == "ADS-B" else 420
            
            if (now_ts - f["last_seen"]) > limit:
                stroj = FLOTILA.get(icao, {"Reg": "???"})
                # --- PUSH NOTIFIKACE (KONEC) ---
                asyncio.create_task(self.send_push_notification(f"❌ **{stroj['Reg']}** přistál nebo zmizel z radaru.❌"))
                
                try:
                    m = await channel.fetch_message(f["msg_id"])
                    await m.edit(embed=await self.create_embed(icao, {}, sig, "MISE UKONČENA", final=True))
                except: pass
                del self.active_flights[icao]
                self.draw_terminal()

    async def create_embed(self, icao, ac, sig, title, final=False):
        stroj = FLOTILA.get(icao, {"Reg": "???", "Typ": "???"})
        f = self.active_flights.get(icao, {})
        color = 0xE74C3C if final else (0x8B4513 if sig == "MLAT" else 0x3498DB)
        nyni = datetime.datetime.now()
        ted_str = nyni.strftime('%H:%M:%S')
        cas_pridano = f.get('published_at', ted_str)
        
        if final: 
            obnova = "Mise ukončena"
        else:
            interval = 20 if f.get("src") != "RapidAPI" else 300
            obnova = f"Příští obnova cca: {(nyni + datetime.timedelta(seconds=interval)).strftime('%H:%M:%S')}"
            
        embed = disnake.Embed(title=f"{'🏁' if final else '🚁'} {title}: {stroj.get('Reg')}", color=color)
        sq = ac.get("squawk") or f.get("saved_squawk", "---")
        
        ident = (
            f"Callsign: `{stroj.get('Callsign', '---')}`\n"
            f"Callsign radar: `{f.get('saved_callsign','---')}`\n"
            f"Reg: `{stroj['Reg']}`\n"
            f"HEX: `{icao}`\n"
            f"Typ: `{stroj['Typ']}`\n"
            f"S/N: `{stroj.get('SN','---')}`\n"
            f"Rok: `{stroj.get('Rok','---')}`\n"
            f"Squawk: `{sq}`\n"
            f"Signál: `{sig}`"
        )
        embed.add_field(name="🚁 Identifikace stroje", value=ident, inline=False)
        
        # --- OPRAVENÁ SEKCE MLAT VS ADSB ---
        if sig == "MLAT":
            v = "❌ Vrtulník letěl v režimu MLAT. Přesná trasa, rychlost a vzdalenost nejsou k dispozici ❌" if final else "❌ Vrtulník letí v režimu MLAT. Data o poloze nejsou k dispozici ❌"
            embed.add_field(name="📡 Stav", value=v, inline=False)
            
            if final:
                embed.add_field(name="📊 Statistiky", value=f"📈 Max: `{f.get('max_alt', 0)}m` | `{f.get('max_gs', 0)}km/h`", inline=False)
                # Odkaz na HISTORII pro MLAT
                trace_url = f"https://globe.adsbexchange.com/?icao={icao}&showTrace={nyni.strftime('%Y-%m-%d')}"
                embed.add_field(name="📜 Historie", value=f"[Zobrazit trasu v archivu]({trace_url})", inline=False)
            else:
                # Odkaz na LIVE pro MLAT
                radar_url = f"https://globe.adsbexchange.com/?icao={icao}"
                embed.add_field(name="🌐 Radar", value=f"[Sledovat LIVE]({radar_url})", inline=False)
        else:
            p_now = f.get("last_pos", (0,0))
            p_start = f.get("start_pos", p_now)
            # Opravené Google Maps odkazy
            g_now = f"https://www.google.com/maps/search/?api=1&query={p_now[0]},{p_now[1]}"
            g_start = f"https://www.google.com/maps/search/?api=1&query={p_start[0]},{p_start[1]}"
            
            embed.add_field(name="🛫 Záchyt", value=f"**[{f.get('start_address', 'Neznámo')}]({g_start})**\n`({p_start[0]:.5f}, {p_start[1]:.5f})`", inline=False)
            
            if final:
                embed.add_field(name="📍 Konec", value=f"**[{f.get('curr_address', 'Neznámo')}]({g_now})**\n`({p_now[0]:.5f}, {p_now[1]:.5f})`", inline=False)
                stats = f"🏁 `{f.get('total_dist',0):.2f} km` | 📈 `{f.get('max_alt')} m` | `{f.get('max_gs')} km/h`"
                embed.add_field(name="📊 Statistiky", value=stats, inline=False)
                trace_url = f"https://globe.adsbexchange.com/?icao={icao}&showTrace={nyni.strftime('%Y-%m-%d')}"
                embed.add_field(name="📜 Historie", value=f"[Zobrazit trasu v archivu]({trace_url})", inline=False)
            else:
                embed.add_field(name="📍 Poloha", value=f"**[{f.get('curr_address', '...')}]({g_now})**\n`({p_now[0]:.5f}, {p_now[1]:.5f})`", inline=False)
                alt = f"{round(self.safe_float(ac.get('alt_baro')) * 0.3048)} m"
                spd = f"{round(self.safe_float(ac.get('gs')) * 1.852)} km/h"
                ziva = f"📏 `{alt}` (Max: `{f.get('max_alt')}m`)\n💨 `{spd}` (Max: `{f.get('max_gs')}km/h`)\n🛤️ `{f.get('total_dist',0):.2f} km`"
                embed.add_field(name="📊 Živá data", value=ziva, inline=False)
                
                live_url = f"https://globe.adsbexchange.com/?icao={icao}"
                embed.add_field(name="🌐 Radar", value=f"[Sledovat LIVE]({live_url})", inline=False)

        if stroj.get("foto"):
            embed.set_image(url=stroj['foto'])
            
        src_footer = f.get("src", "Neznámý")
        footer_t = (
            f"Zdroj: {src_footer} ({sig})\n"
            f"Přidáno: {cas_pridano}\n"
            f"Aktualizováno: {ted_str}\n"
            f"{obnova}"
        )
        embed.set_footer(text=footer_t)
        return embed

# --- SPUŠTĚNÍ ---
if __name__ == "__main__":
    bot = HRBot()
    try: bot.run(TOKEN)
    except KeyboardInterrupt: print("\n👋 Radar systém vypnut uživatelem.")