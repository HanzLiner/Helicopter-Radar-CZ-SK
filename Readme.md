### 🚁 Helicopter Radar Ultimate



Vysoce výkonný hybridní Discord bot navržený pro sledování vrtulníkových flotil v reálném čase na území České republiky a Slovenska.



Lze po změně souboru Flotila.py a Mista.py použít ke sledování letadel kdekoliv na světě.



✨ Klíčové funkce
Integrace tří zdrojů: Čerpá data z ADSB.lol, Airplanes.live a RapidAPI (ADSBExchange) pro zajištění maximálního pokrytí.
Smart Geofencing: Automatická detekce příletů a odletů na nemocničních heliportech, leteckých základnách a soukromých plochách.
Hybridní sledování: Plná podpora pro ADS-B i MLAT (multilateraci) signály.
Terminálový Dashboard: Krásně formátované rozhraní v ASCII stylu pro okamžitý přehled o stavu systému a aktivních letech přímo v konzoli.
Pokročilé Discord Embedy: Dynamické aktualizace misí včetně fotografií strojů, živých dat o výšce/rychlosti a odkazů na Google Maps.



🚀 Jak začít

Požadavky:
Python 3.8 nebo vyšší
Discord Bot Token
RapidAPI klíč (pro přístup k datům ADSBExchange)



Instalace
Klonujte repozitář:

Bash
git clone https://github.com/vase-uzivatelske-jmeno/helicopter-tracker-bot.git
cd helicopter-tracker-bot
Nainstalujte potřebné knihovny:

Bash
pip install disnake aiohttp geopy python-dotenv
V kořenovém adresáři vytvořte soubor .env a vložte své přístupové údaje:

Fragment kódu
DISCORD\_TOKEN=vas\_token\_zde
RAPIDAPI\_KEY=vas\_rapidapi\_klic\_zde
CHANNEL\_ID=1234567890
GUILD\_ID=1234567890



📊 Ukázka Dashboardu
Bot obsahuje terminálové rozhraní pro sledování stavu API a aktivity flotily v reálném čase:



Plaintext
╔════════════════════════════════════════════════════════════════╗
║             🛰️  HYBRID RADAR (ULTIMATE 3-SOURCE)               ║
╠════════════════════════════════════════════════════════════════╣
║ ONLINE: ✅ | UPTIME: 0:55:46 | LATENCE: 156ms                  ║
║ DATABÁZE: 98 strojů | 56 míst                                  ║
╚════════════════════════════════════════════════════════════════╝



🛠️ Použité technologie
Jazyk: Python
Discord API Wrapper: Disnake
Zpracování dat: aiohttp pro asynchronní požadavky
Geoprostorové výpočty: geopy pro výpočet vzdáleností a reverzní geokódování



**EN:**
🚁 Helicopter Radar Ultimate

---

A high-performance hybrid Discord bot designed for real-time tracking of helicopter fleets across the Czech Republic and Slovakia.



Can be used to track aircraft anywhere in the world after modifying the Flotila.py and Mista.py files.



✨ Key Features
Triple-Source Integration: Fetches data from ADSB.lol, Airplanes.live, and RapidAPI (ADSBExchange) for maximum coverage.
Smart Geofencing: Automatically detects arrivals and departures at hospital heliports, airbases, and private landing spots.
Hybrid Tracking: Robust support for both ADS-B and MLAT (Multilateration) signals.
Terminal Dashboard: Beautifully formatted ASCII-style dashboard for real-time monitoring of system health and active flights.
Rich Discord Embeds: Dynamic mission updates including aircraft photos, real-time altitude/speed, and Google Maps location links.



🚀 Getting Started

Prerequisites:
Python 3.8 or higher
A Discord Bot Token
A RapidAPI Key (for ADSBExchange data)



Installation


Clone the repository:

Bash
git clone https://github.com/yourusername/helicopter-tracker-bot.git
cd helicopter-tracker-bot
Install required dependencies:

Bash
pip install disnake aiohttp geopy python-dotenv
Create a .env file in the root directory and fill in your credentials:

Fragment code
DISCORD\_TOKEN=your\_token\_here
RAPIDAPI\_KEY=your\_rapidapi\_key\_here
CHANNEL\_ID=1234567890
GUILD\_ID=1234567890



📊 Dashboard Preview
The bot features a real-time terminal interface to monitor API status and fleet activity at a glance:



Plaintext
╔════════════════════════════════════════════════════════════════╗
║             🛰️  HYBRID RADAR (ULTIMATE 3-SOURCE)               ║
╠════════════════════════════════════════════════════════════════╣
║ ONLINE: ✅ | UPTIME: 0:55:46 | LATENCY: 156ms                  ║
║ DATABASE: 98 Aircraft | 56 Locations                           ║
╚════════════════════════════════════════════════════════════════╝



🛠️ Tech Stack
Language: Python
API Wrapper: Disnake
Data Handling: aiohttp for asynchronous requests
Geospatial: geopy for distance calculations and reverse geocoding

