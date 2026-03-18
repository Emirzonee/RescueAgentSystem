import random
import logging
from typing import List, Tuple, Dict
from dataclasses import dataclass

logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')

@dataclass
class MissionBlueprint:
    mission_id: str
    description: str
    priority_level: str
    coordinates: Tuple[int, int]

@dataclass
class RescueUnit:
    unit_id: str
    primary_capability: str
    movement_speed: str

# Agent kararlarının deterministik olabilmesi için domain verilerini immutable tuple olarak tanımlıyoruz.
AVAILABLE_MISSION_TYPES = (
    ("rescue victim", "high"),
    ("clear debris", "medium"),
    ("map building", "low"),
    ("deliver medicine", "medium")
)

ACTIVE_RESCUE_UNITS = (
    RescueUnit("R1", "search and mapping", "fast"),
    RescueUnit("R2", "medical support", "medium"),
    RescueUnit("R3", "heavy debris removal", "slow")
)

def bootstrap_disaster_zone(mission_count: int, max_coordinate_plane: int = 100) -> Dict[str, List]:
    # LLM halüsinasyonu veya hatalı user input durumunda pipeline'ın çökmesini önlemek için fail-safe.
    if mission_count <= 0:
        logging.warning("Simulation initiated with invalid mission count. Defaulting to 1.")
        mission_count = 1
        
    if not AVAILABLE_MISSION_TYPES:
        raise ValueError("Mission blueprints missing. System cannot calculate target coordinates.")

    generated_missions: List[MissionBlueprint] = []
    
    for index in range(mission_count):
        try:
            task_name, priority = random.choice(AVAILABLE_MISSION_TYPES)
            x_coord = random.randint(0, max_coordinate_plane)
            y_coord = random.randint(0, max_coordinate_plane)
            
            new_mission = MissionBlueprint(
                mission_id=f"T_{index+1}",
                description=task_name,
                priority_level=priority,
                coordinates=(x_coord, y_coord)
            )
            generated_missions.append(new_mission)
            
        except Exception as generation_err:
            # Tekil görev üretimindeki bir bozulma tüm simülasyonu durdurmamalı. O adımı atlayıp devam ediyoruz.
            logging.error(f"Failed to generate mission at index {index}. Reason: {generation_err}")
            continue

    return {
        "missions": generated_missions,
        "rescue_units": list(ACTIVE_RESCUE_UNITS)
    }

if __name__ == "__main__":
    try:
        zone_state = bootstrap_disaster_zone(mission_count=5)
        for mission in zone_state["missions"]:
            print(f"[{mission.priority_level.upper()}] {mission.mission_id}: {mission.description} @ {mission.coordinates}")
    except Exception as critical_err:
        logging.critical(f"System boot failed: {critical_err}")