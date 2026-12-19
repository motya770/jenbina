"""A described-world state for a given moment, with no wall clock and no network.

``create_comprehensive_world_state`` reads the wall clock and global
randomness in several modules. A replay needs the Palo Alto world as it
would be at the simulated time, the same on every run, so this builds the
same ``WorldState`` from the same systems with time passed in explicitly.
"""

from __future__ import annotations

import random
from datetime import datetime
from typing import Callable

from core.environment.environment_simulator import TimeData, WeatherData
from core.environment.location_system import PaloAltoLocationSystem
from core.environment.world_state import WorldState

HOME = "Jenbina's House"
_MOON_PHASES = ("New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
                "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent")


def time_of_day(hour: int) -> str:
    """The same bands as ``EnvironmentSimulator.update_time_data``."""
    if 6 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 21:
        return "evening"
    return "night"


def season(month: int) -> str:
    if month in (12, 1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    return "autumn"


def _weather(now: datetime, rng: random.Random) -> WeatherData:
    base = {"winter": 10.0, "spring": 15.0, "summer": 22.0, "autumn": 15.0}[season(now.month)]
    temperature = round(base + 6.0 * (1 - abs(now.hour - 14) / 14) + rng.uniform(-1.5, 1.5), 1)
    description = rng.choice(("Partly cloudy", "Sunny", "Light breeze", "Clear skies", "Overcast", "Light rain"))
    return WeatherData(
        temperature=temperature, humidity=round(rng.uniform(45, 75), 1), description=description,
        wind_speed=round(rng.uniform(2, 8), 1), pressure=round(rng.uniform(1005, 1020), 1),
        visibility=round(rng.uniform(8, 12), 1), sunrise="06:50", sunset="17:00", timestamp=now,
    )


def _mood_factors(weather: WeatherData, time: TimeData) -> dict[str, float]:
    comfort = 1.0 if 18 <= weather.temperature <= 24 else 0.8 if 15 <= weather.temperature <= 27 else 0.4
    light = 1.0 if time.is_daytime else 0.6 if time.time_of_day == "evening" else 0.2
    sky = weather.description.lower()
    mood = 1.0 if "sunny" in sky else 0.4 if "rain" in sky else 0.7 if "cloud" in sky else 0.8
    return {"temperature_comfort": comfort, "light_level": light, "weather_mood": mood,
            "seasonal_comfort": 1.0 if time.season in ("spring", "autumn") else 0.7}


def simulated_world_state(person_location: str, now: datetime, seed: int = 0) -> WorldState:
    """The Palo Alto world at ``now`` around ``person_location``.

    Weather is drawn from a generator seeded by ``seed`` and the hour, so it
    is stable within an hour and the same on every run.
    """
    rng = random.Random(f"weather:{seed}:{now:%Y-%m-%d %H}")
    places = PaloAltoLocationSystem()
    current = places.get_location(person_location) or places.get_location(HOME)
    weather = _weather(now, rng)
    time = TimeData(
        current_time=now, day_of_week=now.strftime("%A"), is_daytime=7 <= now.hour < 17,
        time_of_day=time_of_day(now.hour), season=season(now.month), moon_phase=_MOON_PHASES[now.day % 8],
    )
    return WorldState(
        weather_data=weather,
        time_data=time,
        current_location_info=current,
        nearby_locations=places.get_nearby_locations(current.name, radius_km=5.0),
        open_locations=places.get_open_locations(now),
        current_events=[],
        mood_factors=_mood_factors(weather, time),
        environment_description=f"{time.time_of_day.capitalize()} in Palo Alto, {weather.description.lower()}.",
        current_neighborhood=places.get_neighborhood("Downtown Palo Alto"),
        activity_suggestion=places.get_daily_activity_suggestion(now),
    )


def world_state_factory(clock: Callable[[], datetime], seed: int = 0) -> Callable[..., WorldState]:
    """A ``world_state_factory`` for the beat's context that reads ``clock``."""
    def make(person_location: str = HOME, **_ignored) -> WorldState:
        return simulated_world_state(person_location, clock(), seed)
    return make
