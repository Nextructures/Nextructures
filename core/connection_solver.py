"""
connection_solver.py

Native Tekla Connection Solver Engine for OpenBIM / NexTructures.
Analyzes 3D structural geometry, beam-to-column and beam-to-beam intersections,
and auto-generates standard Tekla Structures parametric connections:
  - Component 1004 / 1042: Baseplate (standard base plate and stiffened base plate with anchor bolts & gussets)
  - Component 146 / 144: Shear Tab / Fin Plate (shear plates with bolt clusters and AISC capacity checks)
  - Component 141: Clip Angle Connection (double web angles with bolt patterns)
  - Component 1003: Stiffener (flange and web stiffeners with corner clips)
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Dict, Any, List, Optional, Tuple, Union

from .profiles import ProfileCatalog, catalog as default_catalog
from .connections import (
    WeldType, BoltGrade, WeldDefinition, BoltPattern,
    PlateDefinition, Baseplate, ShearTab, ClipAngle, Stiffener, Endplate,
    MomentEndplate, SpliceConnection
)
from .wrench_clearance import WrenchClearanceValidator, WrenchClearanceReport
from .structural_elements import (
    StructuralElement, StructuralBeam, StructuralColumn,
    Point3D, Vector3D, ElementType
)


class TeklaComponentType(IntEnum):
    """Standard Tekla Structures System Component Numbers."""
    BASEPLATE_1004 = 1004          # Standard Column Base Plate
    STIFFENED_BASEPLATE_1042 = 1042 # Base Plate with Stiffener Gussets
    SHEAR_TAB_146 = 146            # Fin Plate / Shear Tab Connection
    END_PLATE_144 = 144            # Bolted End Plate Shear Connection
    MOMENT_ENDPLATE_142 = 142      # Two-Sided / Extended Moment Endplate
    CLIP_ANGLE_141 = 141           # Double Clip Angle Connection
    STIFFENER_1003 = 1003          # Column / Beam Web & Flange Stiffeners
    SPLICE_77 = 77                 # Column / Beam Splice Connection
    HAUNCH_40 = 40                 # Beam to Column Haunch Connection
    APEX_HAUNCH_106 = 106          # Rafter Apex Haunch Connection
    MULTI_BRACE_20 = 20            # Multi-Brace / Chevron Tube Gusset Connection
    CRANE_RAIL_7 = 7               # Crane Rail with Adjustable Clips
    CRANE_GIRDER_28 = 28           # Crane Runway Girder Splice & Fixing
    PURLIN_OVERLAP_1 = 1           # Cold-Formed Purlin Overlap Connection
    PURLIN_SPLICE_75 = 75          # Purlin Sleeve Splice Connection
    STAIRS_S71 = 71                # Industrial Straight Staircase
    HANDRAIL_S82 = 82              # Industrial Handrails & Stanchions
    CAGED_LADDER_S35 = 35          # Caged Industrial Access Ladder
    SANDWICH_WALL_57 = 57          # Precast Concrete Sandwich Wall Panels
    HOLLOWCORE_SLAB_56 = 56        # Precast Hollowcore Floor Layout
    CELLULAR_BEAM_S90 = 90         # Castellated & Cellular Beams
    CORNER_SNIP_1060 = 1060        # Corner Chamfers / Weld Clearance Snips
    ANCHOR_BOLT_1047 = 1047        # Cast-In Anchor Bolt Group & Template Layout
    SAG_ROD_74 = 74                # Anti-Sag Purlin Bracing System & Apex Ties
    LIFTING_ANCHOR_80 = 80         # Precast Concrete Lifting Anchors & Rigging Clutches
    ANCHOR_CHANNEL_126 = 126       # Cast-In Anchor Channels & T-Head Bolts (Halfen HTA/HZA)
    PIPE_SADDLE_22 = 22            # Tubular Saddle Coping & CNC Pipe Profiling
    SURFACE_COATING_93 = 93        # Steel Surface Preparation & Protective Coating System (ISO 12944)
    TRUSS_S78 = 78                 # Parametric Steel Truss & Open Web Steel Joist (S78)
    REBAR_COUPLER_79 = 79          # Concrete Rebar Couplers, Mechanical Splices & End Anchors (79)
    LATTICE_TOWER_S37 = 37         # Steel Transmission Tower & Telecommunication Mast (S37)
    CRANE_GIRDER_S73 = 73          # Industrial Crane Runway Girder & Rail Detailing (S73)
    TILTUP_BRACING_1055 = 1055     # Precast Concrete Tilt-Up Wall Panel Erection Bracing (1055)
    PEB_PORTAL_FRAME_S53 = 53      # Pre-Engineered Building Tapered Portal Frame (S53)
    PURLIN_CLEAT_SYSTEM_102 = 102  # Cold-Formed Z/C Purlin & Cleat System (102)
    CLADDING_PANEL_S91 = 91        # Corrugated Sheeting & Sandwich Cladding (S91)
    BOX_GIRDER_S99 = 99            # Steel Trapezoidal Tub Box Girder (S99)
    CABLE_STAY_ANCHOR_105 = 105    # Structural Cable-Stayed & Hanger Anchorage (105)
    POT_BEARING_1051 = 1051        # Heavy Structural Pot & Spherical Bridge Bearing (1051)
    SHEAR_STUD_GROUP_1010 = 1010   # Headed Welded Shear Stud Layout (1010)
    OFFSHORE_JACKET_NODE_S76 = 76  # Offshore Tubular Jacket Leg & Ring-Stiffened Node (S76)
    OFFSHORE_PAD_EYE_70 = 70       # Heavy Lift Pad Eye & Lifting Trunnion (70)
    POST_TENSION_TENDON_S98 = 98   # Segmental Precast Post-Tensioning Tendon Ducts (S98)
    MARINE_FENDER_BOLLARD_1070 = 1070 # Quay Wall Mooring Bollard & Rubber Marine Fender (1070)
    WIND_TOWER_SEGMENT_1093 = 1093 # Wind Turbine Tubular Tower & Bolted Ring Flange (S93)
    BLAST_CLADDING_WALL_S84 = 84   # Blast-Resistant Industrial Cladding & Rebound Support (S84)
    SUBSEA_SUCTION_PILE_1079 = 1079 # Subsea Suction Pile & Foundation Mooring Anchor (S79)
    SUBSTATION_GANTRY_S43 = 43     # High-Voltage Substation Gantry A-Frame & Busbars (S43)
    CONVEYOR_GALLERY_S95 = 95      # Overland & Plant Belt Conveyor Truss Gallery & Bents (S95)
    TRANSFER_CHUTE_1072 = 1072     # Heavy Bulk Material Transfer Chute with Hardox/Ceramic Wear Liners (1072)
    STACKER_LUFFING_HINGE_1084 = 1084 # Radial Stacker & Reclaimer Boom Luffing Pivot Hinge & Slewing Bearing (1084)
    VIBRATING_SCREEN_SKID_S88 = 88 # Vibrating Screen & Crusher Heavy Support Skid with Spring Isolators (S88)
    FLUE_GAS_STACK_S94 = 94        # Industrial Flue Gas Stack & Aerodynamic Helical Strakes (S94)
    GUYED_MAST_S39 = 39            # Guyed Communication & Flare Mast with Cable Anchors & Turnbuckles (S39)
    EXPANSION_JOINT_1088 = 1088    # High-Temperature Flue Ductwork Expansion Joints & Baffles (1088)
    SILO_RING_GIRDER_1095 = 1095   # Bulk Storage Silo Hopper Cone Transition Ring Girder & Skirt (1095)
    HYDRO_PENSTOCK_S96 = 96        # High-Head Hydroelectric Steel Penstock & Expansion Slip Joint (S96)
    PENSTOCK_BIFURCATION_1096 = 1096 # Penstock Wye Bifurcation Branch & Internal Sickle Beam (1096)
    TAINTER_RADIAL_GATE_1098 = 1098 # Spillway Tainter / Radial Crest Gate & Trunnion Hub (1098)
    ROLLER_GATE_S87 = 87           # Vertical Lift Roller Sluice Gate & Wheel Carriages (S87)
    HORTON_SPHERE_S97 = 97         # Horton Spherical Pressure Storage Vessel & Tangential Column Legs (S97)
    CRYOGENIC_LNG_TANK_1097 = 1097 # Cryogenic LNG Double-Wall Full-Containment Tank & Suspended Deck (1097)
    API650_FLOATING_ROOF_S86 = 86  # API 650 Storage Tank & Floating Roof Pontoon Buoyancy (S86)
    ALUMINUM_GEODESIC_DOME_1099 = 1099 # Self-Supporting Reticulated Aluminum Geodesic Domed Roof (1099)
    OFFSHORE_FLARE_BOOM_S89 = 89   # Offshore Cantilever Truss Flare Boom & Kingpost Pivot Pin (S89)
    CANTILEVER_HELIDECK_1094 = 1094 # Offshore Cantilever Helicopter Landing Deck & Mesh (1094)
    MARINE_JETTY_TRESTLE_S85 = 85  # Marine Jetty Loading Trestle Pipe Rack & Expansion Bents (S85)
    DOLPHIN_CATWALK_1089 = 1089    # Berthing Dolphin Catwalk Access Gangway & Swivel Bearing (1089)
    OFFSHORE_LIFTING_TRUNNION_S92 = 92 # Offshore Heavy Lift Modular Trunnion & Pad-Eye System (S92)
    TOPSIDE_PROCESS_SKID_1091 = 1091 # Topside Modular Process Skid Base Frame & Equipment Saddles (1091)
    DRILLING_CANTILEVER_MAST_S83 = 83 # Offshore Cantilever Drilling Mast & Substructure Rig Floor (S83)
    TELESCOPIC_W2W_GANGWAY_1083 = 1083 # Marine Walk-to-Work (W2W) Motion-Compensated Telescopic Gangway (1083)
    OFFSHORE_SUBSEA_TEMPLATE_S81 = 81 # Subsea Drilling Mudline Template & Wellhead Guide Base (S81)
    SLAY_PIPELAY_STINGER_1092 = 1092 # Offshore S-Lay Pipe Laying Articulated Stinger & Roller Supports (1092)
    JLAY_PIPELAY_TOWER_1085 = 1085 # Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders (1085)
    SUBSEA_FLOWLINE_JUMPER_1086 = 1086 # Subsea Flowline Jumper Spool & Tie-In Goose-Neck Swivel Flanges (1086)
    SUBSEA_PLET_PLEM_S72 = 72      # Subsea Pipeline End Termination (PLET/PLEM) & Mudmat Foundation (S72)
    RIGGING_SPREADER_BAR_1081 = 1081 # Offshore Heavy Lift Rigging Spreader Bar & Spreader Frame (1081)
    SUBSEA_MIDWATER_ARCH_1082 = 1082 # Subsea Flexible Riser Mid-Water Arch (MWA) & Tether Gravity Base (1082)
    FPSO_TURRET_GANTRY_1087 = 1087 # FPSO Internal/External Mooring Turret Gantry & Hawse Table (1087)
    OFFSHORE_LAUNCH_RUNNER_S68 = 68 # Offshore Jacket Launch Leg Runners & Barge Rocker Skidways (S68)
    SUBSEA_CROSSING_SLEEPER_1073 = 1073 # Subsea Pipeline Crossing Bridge Sleeper & Mattress (1073)
    MOORING_CHAIN_FAIRLEAD_1074 = 1074 # Offshore Mooring Chain Fairlead & Swivel Sheave Foundation (1074)
    TLP_TENDON_PORCH_1075 = 1075 # Tension Leg Platform (TLP) Tendon Porch & Top Tie-Off Connector (1075)
    SEMI_COLUMN_PONTOON_NODE_S65 = 65 # Semi-Submersible Column-to-Pontoon Node & Internal Bulkheads (S65)
    SUBSEA_PLR_BARREL_SKID_1076 = 1076 # Subsea Pipeline Pig Launcher/Receiver (PLR) Barrel Skid (1076)
    MONOPILE_TRANSITION_PIECE_S63 = 63 # Offshore Wind Monopile Transition Piece (TP) Connection (S63)
    FLOATING_DRYDOCK_PONTOON_1077 = 1077 # Marine Floating Drydock Pontoon Truss Frame (1077)
    SUBSEA_FLOWLINE_COLLET_SPOOL_1078 = 1078 # Subsea Pipeline Tie-In Flowline Goose-Neck Swivel Spool & Collet Hub (1078)
    OFFSHORE_SPAR_TRUSS_NODE_S62 = 62 # Offshore Semi-Sub / Spar Truss Bracing Cast Node & Diaphragm Ring (S62)
    FOWT_TRIANGULAR_BRACING_1080 = 1080 # Floating Offshore Wind (FOWT) Semi-Sub Triangular Bracing & Mooring Porch (1080)
    PORT_CRANE_STORM_POCKET_S59 = 59 # Port Marine Quayside Container Crane Rail Trench & Storm Pin Pocket (S59)
    SUBSEA_WELLHEAD_PROTECTOR_S67 = 67 # Subsea Wellhead Protective Structure Trapeze (S67)
    SPAR_HULL_KEEL_TRUNNION_1090 = 1090 # Offshore Spar Hull Keel Trunnion & Mid-Depth Truss Node (1090)
    OFFSHORE_JACKET_SKIRT_SLEEVE_S61 = 61 # Offshore Wind Jacket Skirt Sleeve Pile Cluster & Grout Seal (S61)
    RORO_LINKSPAN_RAMP_1071 = 1071 # Marine Quayside Ro-Ro Ferry Linkspan Ramp & Kingpost Pivot Hinge (1071)
    SUBSEA_PIPELINE_GRAVITY_ANCHOR_1069 = 1069 # Subsea Pipeline Gravity Base Mudmat Anchor & Swivel Yoke (1069)
    OFFSHORE_MONOPOD_CLAMP_NODE_S64 = 64 # Offshore Monopod Platform Braced Caisson Guide & Split Clamp (S64)
    QUAY_WALL_TIEBACK_WALING_S58 = 58 # Marine Harbor Quay Wall Tie-Back Anchor Rod & Waling Channel (S58)
    DYNAMIC_CABLE_BEND_RESTRICTOR_1068 = 1068 # Dynamic Subsea Power Cable Touchdown Protection & Bend Restrictor Arch (1068)
    OFFSHORE_TLP_TETHER_TEMPLATE_S66 = 66 # Offshore TLP Tether Foundation Template & Flex-Joint Receptacle (S66)
    MARINE_GBS_BALLAST_CELL_1067 = 1067 # Marine Gravity Base Structure (GBS) Caisson Ballast Cell & Diaphragm (1067)
    SUBSEA_RISER_BASE_FOUNDATION_S55 = 55 # Subsea Riser Base (SRB) Foundation & Articulated Gooseneck Porch (S55)
    CABLE_STAYED_TOWER_SADDLE_1066 = 1066 # Cable-Stayed Bridge Tower Saddle & Multi-Strand Friction Anchor Head (1066)
    OFFSHORE_INTERNAL_TURRET_MOORING_1065 = 1065 # FPSO Internal Turret Mooring Bearing Collar & Support Ring Girder (1065)
    MARINE_BREAKWATER_CAISSON_NODE_S60 = 60 # Marine Breakwater Caisson Node & Perforated Jarlan Wall (S60)
    SUBSEA_CHRISTMAS_TREE_GUIDE_BASE_1064 = 1064 # Subsea Christmas Tree Permanent Guide Base & Gimbal Ring (1064)
    OFFSHORE_DRILLING_ROTARY_TABLE_SUBSTRUCTURE_S69 = 69 # Offshore Drilling Floor Rotary Table Substructure & Setback Truss (S69)
    SUBSEA_INLINE_TEE_SKID_1063 = 1063 # Subsea Pipeline In-Line Tee (ILT) & Valve Skid Foundation (1063)
    OFFSHORE_WORKOVER_RIG_SKID_S54 = 54 # Offshore Deck Cantilever Workover Rig Skid Substructure & Claw Jaws (S54)
    FLOATING_BREAKWATER_ATTENUATOR_1062 = 1062 # Marine Floating Breakwater Wave Attenuator Pontoon & Tendon Coupler (1062)
    OFFSHORE_SUBSTATION_STABBING_CONE_S52 = 52 # Offshore Wind Substation Jacket Topsides Stabbing Cone & Grout Annulus (S52)
    SUBSEA_PIG_RECEIVER_SKID_1061 = 1061 # Subsea Pipeline Pig Trap Receiver Skid & Dual Y-Piece Manifold (1061)
    OFFSHORE_TLP_COLUMN_PONTOON_NODE_S53 = 53 # Offshore TLP Pontoon-to-Column Ring Diaphragm Joint & Tendon Porch Doubler (S53)
    FLOATING_WEC_OWC_SUBSTRUCTURE_1059 = 1059 # Marine Floating Wave Energy Converter (WEC) Oscillating Water Column (1059)
    OFFSHORE_JACKET_JTUBE_BELLMOUTH_S51 = 51 # Offshore Wind Jacket J-Tube Dynamic Export Cable Clamp & Bellmouth Node (S51)
    SUBSEA_EPRS_REPAIR_CLAMP_1058 = 1058 # Subsea Pipeline Emergency Repair System (EPRS) Structural Clamp & Gripper (1058)
    OFFSHORE_MODULAR_SPREADER_FRAME_1057 = 1057 # Offshore Heavy Lift Modular Spreader Frame & Corner Shackle Box (1057)
    OFFSHORE_SEMI_BRACING_KNODE_S48 = 48 # Floating Semi-Submersible Pontoon-to-Bracing Cast K-Node & Ring Stiffener (S48)
    OFFSHORE_MONOPILE_CABLE_HANGOFF_S47 = 47 # Offshore Wind Monopile Internal Cable Hang-Off Deck Node & Gas Seal (S47)
    SUBSEA_ROV_TOOLING_BASKET_1056 = 1056 # Subsea ROV Tooling Deployment Basket & Skid (1056)
    OFFSHORE_SPAR_MOORING_HAWSE_S46 = 46 # Offshore Floating Spar Mooring Hawse Pipe & Chain Stopper Node (S46)
    OFFSHORE_FOWT_TETHER_TENSIONER_1054 = 1054 # Offshore Wind Floating Substructure Tether Tensioner Porch (1054)
    OFFSHORE_BOAT_LANDING_LADDER_S45 = 45 # Offshore Monopile Boat Landing Fender Ladder & Shock Absorber (S45)
    SUBSEA_SUCTION_PILE_HEAD_1052 = 1052 # Subsea Suction Pile Top Head Bulkhead & Padeye Mooring Hub (1052)
    OFFSHORE_JACKET_PILE_SLEEVE_S44 = 44 # Offshore Wind Jacket Pile Sleeve & Grout Annulus Connection (S44)
    SUBSEA_PIPELINE_LEAK_CLAMP_1053 = 1053 # Subsea Pipeline Pinhole / Enclosure Leak Repair Clamp (1053)
    OFFSHORE_HELIDECK_SUPPORT_NODE_S42 = 42 # Offshore Topsides Helideck Support Truss Node & Vibration Damper Mount (S42)
    SUBSEA_MUDMAT_TRI_PLATE_1050 = 1050 # Subsea Mudmat Deployment Lifting Bridle & Triplate Rigging Node (1050)
    OFFSHORE_MONOPILE_JTUBE_CENTRALIZER_S41 = 41 # Offshore Monopile Internal J-Tube Centralizer Clamp & Elastomeric Guide (S41)
    SUBSEA_PIPELINE_PIG_CATCHER_1049 = 1049 # Subsea Pipeline Pig Catcher Trap Basket & Perforated Strainer Barrel (1049)
    OFFSHORE_JACKET_MUDMAT_FLAP_S50 = 50 # Offshore Jacket Mudmat Corner Fold-Down Flap & Hinged Deployment Strut (S50)
    SUBSEA_MUDMAT_SWIVEL_YOKE_1048 = 1048 # Subsea Mudmat Deployment Swivel Yoke & Articulated Bridle Hinge (1048)
    OFFSHORE_MONOPILE_ANODE_CAGE_S38 = 38 # Offshore Wind Monopile Anode Cage & Bracelet Grounding Boss (S38)
    SUBSEA_PIPELINE_SWIVEL_RING_1046 = 1046 # Subsea Pipeline Dual-Flange Swivel Misalignment Ring & Tie-In Ball Joint (1046)
    OFFSHORE_TOPSIDES_SEAFASTENING_STANCHION_S36 = 36 # Offshore Topsides Module Seafastening Stanchion & Tubular Diagonal Grillage Tie (S36)
    SUBSEA_MIDWATER_ARCH_BUOYANCY_1045 = 1045 # Subsea Mid-Water Arch (MWA) Buoyancy Tank Saddle Clamp & Tether Linkage (1045)
    OFFSHORE_JACKET_WALKWAY_LANDING_S34 = 34 # Offshore Jacket Cantilever Access Walkway Landing & Rest Platform (S34)
    SUBSEA_UMBILICAL_TERMINATION_ASSEMBLY_1043 = 1043 # Subsea Umbilical Termination Assembly (UTA) Structural Landing Porch (1043)
    OFFSHORE_TURBINE_INTERNAL_PLATFORM_S49 = 49 # Offshore Wind Turbine Monopile Internal Cable Deck & Air-Tight Platform (S49)
    SUBSEA_PIPELINE_SPOOL_CRADLE_1041 = 1041 # Subsea Pipeline Tie-In Rigid Spool / Jumper Saddle Clamp & Alignment Cradle (1041)
    OFFSHORE_TP_MONORAIL_CRANE_S33 = 33 # Offshore Wind Jacket TP Internal Monorail Crane Girder & Hoist Trolley Run (S33)
    SUBSEA_PIPELINE_VALVE_SKID_1039 = 1039 # Subsea ROV-Operated Pipeline Isolation Valve Skid & Actuator Cage (1039)
    OFFSHORE_FLARE_REST_PLATFORM_S32 = 32 # Offshore Topsides Modular Flare Stack Intermediate Rest Platform & Ladder Cage (S32)
    SUBSEA_VERTEBRAE_BEND_RESTRICTOR_1038 = 1038 # Subsea Flexible Jumper Vertebrae Bend Restrictor Spine & Collar Clamp (1038)
    OFFSHORE_MONOPILE_EXTERNAL_PLATFORM_S30 = 30 # Offshore Wind Monopile External Work Platform & J-Tube Caisson Clamping Collar (S30)
    SUBSEA_PIPELINE_HYDROTEST_CAP_SKID_1037 = 1037 # Subsea Pipeline Pre-Commissioning Flooding & Hydrotest Cap Skid (1037)
    OFFSHORE_HELIDECK_STAIR_TOWER_S31 = 31 # Offshore Topsides Helideck Access Stair Tower & Cantilever Intermediate Landing (S31)
    SUBSEA_DEH_PIGGYBACK_CLAMP_1036 = 1036 # Subsea Pipeline Direct Electrical Heating (DEH) Piggyback Cable Guide Clamp (1036)
    OFFSHORE_TP_BOAT_LANDING_FENDER_S29 = 29 # Offshore Wind TP External Boat Landing Shock Cell Fender Buffer (S29)
    SUBSEA_MUDMAT_RETRACTABLE_SKIRT_1035 = 1035 # Subsea Mudmat Retractable Mud Skirt & Geotechnical Suction Relief Port (1035)
    OFFSHORE_DAVIT_CRANE_PEDESTAL_S28 = 28 # Offshore Topsides Heavy Davit Crane Pedestal Foundation & Slewing Ring Adaptor (S28)
    SUBSEA_PIPELINE_CROSSING_BRIDGE_1034 = 1034 # Subsea Pipeline Free Span Crossing Bridge Support Skid & Wedge Jack (1034)
    OFFSHORE_WIND_TP_REST_PLATFORM_S27 = 27 # Offshore Wind TP Internal Intermediate Rest Platform & Grating Trapdoor (S27)
    SUBSEA_UMBILICAL_CABLE_PROTECTION_TUBE_1033 = 1033 # Subsea Umbilical Dynamic Cable Protection Tube (CPT) Hang-Off Collar (1033)
    OFFSHORE_CELLAR_DECK_DRAIN_SUMP_S26 = 26 # Offshore Topsides Cellar Deck Open Drain Caisson Sump & Slops Tank (S26)
    SUBSEA_PIG_SIGNALLER_FLANGE_1032 = 1032 # Subsea Pipeline Intrusive Pig Signaller Branch Nozzle & DBB Valve (1032)
    OFFSHORE_TURBINE_BLADE_RACK_S25 = 25 # Offshore WTIV Deck Turbine Blade Rack & Modular Stacking Grillage (S25)
    SUBSEA_HOT_STAB_MANIFOLD_PANEL_1031 = 1031 # Subsea ROV Dual-Port Hot-Stab Hydraulic Interface Manifold Panel (1031)
    OFFSHORE_MONOPILE_INTERNAL_LADDER_REST_S24 = 24 # Offshore Monopile Internal Suspended Ladder Track & Rest Flap (S24)
    SUBSEA_INLINE_SLED_TEE_1030 = 1030 # Subsea Pipeline Inline Sled (ILS) & Branch Tee Module (1030)
    OFFSHORE_JACKET_GROUT_SENSOR_S23 = 23 # Offshore Jacket Grout Monitoring Sensor Bracket & Infill Tubing Clamp (S23)
    SUBSEA_CHOKE_VALVE_SKID_1029 = 1029 # Subsea Production Manifold Multipath Choke Valve Skid (1029)
    OFFSHORE_MONOPILE_SCOUR_COLLAR_S21 = 21 # Offshore Wind Monopile Seabed Scour Protection Collar & Frond Mat Flange (S21)
    SUBSEA_MUDMAT_BALLAST_TRAY_1028 = 1028 # Subsea Mudmat Ballast Tray & Clump Weight Receptacle (1028)
    OFFSHORE_TURBINE_NACELLE_BEDPLATE_S19 = 19 # Offshore WTG Nacelle Cast Steel Bedplate & Yaw Bearing Bulkhead (S19)
    SUBSEA_FLOWLINE_PULL_IN_HEAD_1027 = 1027 # Subsea Flowline First-End Pull-In Head & Laydown Rigging Sled (1027)
    OFFSHORE_JACKET_CAISSON_GUIDE_S18 = 18 # Offshore Jacket Submerged Pump Caisson Guide Funnel & Resilient Centralizer (S18)
    SUBSEA_PIPELINE_LAYDOWN_HEAD_1026 = 1026 # Subsea Pipeline Laydown Head & Rigging Bridle (1026)
    OFFSHORE_TURBINE_TOWER_FLANGE_S17 = 17 # Offshore WTG Tower Base Segmented L-Flange & Pre-Stressed Stud Connection (S17)
    SUBSEA_WELLHEAD_DEBRIS_CAP_1025 = 1025 # Subsea Wellhead Protective Debris Cap & ROV Running Tool Receptacle (1025)
    OFFSHORE_ESCAPE_CHUTE_PLATFORM_S16 = 16 # Offshore Topsides Cantilever Escape Chute & Lifeboat Muster Platform (S16)
    SUBSEA_ACOUSTIC_TRANSPONDER_SKID_1024 = 1024 # Subsea Pipeline Acoustic Transponder Stand & Pyramid Skid (1024)
    OFFSHORE_TURBINE_TRANSFORMER_DECK_S15 = 15 # Offshore WTG Monopile Suspended Transformer Deck & Shear Mounts (S15)
    SUBSEA_ROV_ROTARY_ACTUATOR_BUCKET_1023 = 1023 # Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Bucket (1023)
    OFFSHORE_WORKBOAT_MOORING_BOOM_S14 = 14 # Offshore Topsides Cantilever Workboat Mooring Boom & Tieback Stanchion (S14)
class IntersectionType(Enum):
    """Classified 3D structural joint intersection types."""
    COLUMN_BASE = "COLUMN_BASE"
    BEAM_TO_COLUMN_FLANGE = "BEAM_TO_COLUMN_FLANGE"
    BEAM_TO_COLUMN_WEB = "BEAM_TO_COLUMN_WEB"
    BEAM_TO_BEAM = "BEAM_TO_BEAM"
    COLUMN_STIFFENER = "COLUMN_STIFFENER"
    COLUMN_SPLICE = "COLUMN_SPLICE"
    BEAM_SPLICE = "BEAM_SPLICE"
    UNKNOWN = "UNKNOWN"


@dataclass
class MemberInfo:
    """Normalized structural member representation for geometric solver."""
    id: int
    guid: str
    name: str
    element_type: str  # "COLUMN", "BEAM", "BRACE", "PLATE"
    profile: str
    material: str
    start_point: Tuple[float, float, float]
    end_point: Tuple[float, float, float]
    center_point: Tuple[float, float, float]
    length: float
    depth: float       # Section depth d (mm)
    flange_width: float# Flange width bf (mm)
    flange_thick: float# Flange thickness tf (mm)
    web_thick: float   # Web thickness tw (mm)
    raw_object: Any = None

    @property
    def direction(self) -> Tuple[float, float, float]:
        dx = self.end_point[0] - self.start_point[0]
        dy = self.end_point[1] - self.start_point[1]
        dz = self.end_point[2] - self.start_point[2]
        l = max(1e-6, self.length)
        return (dx / l, dy / l, dz / l)

    @property
    def is_vertical(self) -> bool:
        dir_z = abs(self.direction[2])
        return dir_z > 0.85 or self.element_type == "COLUMN"


@dataclass
class GeneratedConnection:
    """Parametric connection generated by TeklaConnectionSolver."""
    connection_id: int
    guid: str
    component_number: int          # e.g. 1004, 1042, 146, 144, 141, 1003
    component_name: str            # e.g. "Base Plate (1004)"
    intersection_type: str         # "COLUMN_BASE", "BEAM_TO_COLUMN_FLANGE", etc.
    primary_member_id: int
    secondary_member_id: Optional[int]
    location: Tuple[float, float, float]
    plates: List[Dict[str, Any]] = field(default_factory=list)
    bolts: List[Dict[str, Any]] = field(default_factory=list)
    welds: List[Dict[str, Any]] = field(default_factory=list)
    copes: Optional[Dict[str, Any]] = None
    engineering_checks: Dict[str, Any] = field(default_factory=dict)
    attributes: Dict[str, Any] = field(default_factory=dict)
    clearance_gap: float = 10.0
    fitted_secondary_endpoint: Optional[Tuple[float, float, float]] = None
    cutback_length: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert connection data to plain dictionary."""
        return {
            "connection_id": self.connection_id,
            "guid": self.guid,
            "component_number": self.component_number,
            "component_name": self.component_name,
            "intersection_type": self.intersection_type,
            "primary_member_id": self.primary_member_id,
            "secondary_member_id": self.secondary_member_id,
            "location": list(self.location),
            "plates": self.plates,
            "bolts": self.bolts,
            "welds": self.welds,
            "copes": self.copes,
            "engineering_checks": self.engineering_checks,
            "attributes": self.attributes,
            "clearance_gap": self.clearance_gap,
            "fitted_secondary_endpoint": list(self.fitted_secondary_endpoint) if self.fitted_secondary_endpoint else None,
            "cutback_length": self.cutback_length
        }

    def to_scene_objects(self) -> List[Dict[str, Any]]:
        """Converts generated plates into renderable scene objects."""
        return list(self.plates)


class TeklaConnectionSolver:
    """
    Intelligent structural intersection analyzer and Tekla connection generator.
    Automatically detects structural framing intersections (beam-column, beam-beam, column base)
    and applies standard Tekla components with full parametric engineering detailing.
    """

    def __init__(
        self,
        tolerance: float = 200.0,
        default_bolt_dia: float = 20.0,
        default_bolt_grade: str = "A325",
        default_weld_size: float = 6.0,
        default_plate_material: str = "S355JR",
        profile_catalog: Optional[ProfileCatalog] = None
    ):
        self.tolerance = tolerance
        self.default_bolt_dia = default_bolt_dia
        self.default_bolt_grade = default_bolt_grade
        self.default_weld_size = default_weld_size
        self.default_plate_material = default_plate_material
        self.catalog = profile_catalog or default_catalog
        self._next_conn_id = 10001
        self._next_plate_id = 50001

    # -------------------------------------------------------------------------
    # Member Normalization & Geometry Analysis
    # -------------------------------------------------------------------------

    def normalize_member(self, obj: Union[Dict[str, Any], StructuralElement]) -> MemberInfo:
        """Converts dict or StructuralElement into a standardized MemberInfo."""
        if isinstance(obj, dict):
            m_id = int(obj.get("id", 1))
            guid = str(obj.get("guid", f"mem-{m_id}"))
            name = str(obj.get("name", f"Member {m_id}"))
            m_type = str(obj.get("type", "BEAM")).upper()
            prof = str(obj.get("profile", "HEA300"))
            mat = str(obj.get("material", "S355JR"))

            sp = obj.get("start_point")
            ep = obj.get("end_point")
            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 3000.0))
            dy = float(obj.get("dy", 300.0))
            dz = float(obj.get("dz", 300.0))

            if sp and ep:
                sp_pt = (float(sp[0]), float(sp[1]), float(sp[2]))
                ep_pt = (float(ep[0]), float(ep[1]), float(ep[2]))
            elif m_type == "COLUMN":
                sp_pt = (cx, cy, cz - dz / 2.0)
                ep_pt = (cx, cy, cz + dz / 2.0)
            else:
                sp_pt = (cx - dx / 2.0, cy, cz)
                ep_pt = (cx + dx / 2.0, cy, cz)

            cnt_pt = (
                (sp_pt[0] + ep_pt[0]) / 2.0,
                (sp_pt[1] + ep_pt[1]) / 2.0,
                (sp_pt[2] + ep_pt[2]) / 2.0,
            )
            length = math.dist(sp_pt, ep_pt)
            raw = obj

        else:
            # StructuralElement instance
            m_id = getattr(obj, "id", 1)
            guid = getattr(obj, "guid", str(uuid.uuid4()))
            name = getattr(obj, "name", f"Member {m_id}")
            m_type = obj.element_type.name if hasattr(obj, "element_type") else "BEAM"
            prof = getattr(obj, "profile_string", "HEA300")
            mat = getattr(obj, "material_string", "S355JR")

            sp_attr = getattr(obj, "start_point", Point3D(0, 0, 0))
            ep_attr = getattr(obj, "end_point", Point3D(0, 0, 3000))
            sp_pt = (sp_attr.x, sp_attr.y, sp_attr.z)
            ep_pt = (ep_attr.x, ep_attr.y, ep_attr.z)
            cnt_pt = (
                (sp_pt[0] + ep_pt[0]) / 2.0,
                (sp_pt[1] + ep_pt[1]) / 2.0,
                (sp_pt[2] + ep_pt[2]) / 2.0,
            )
            length = math.dist(sp_pt, ep_pt)
            raw = obj

        # Retrieve profile cross-section geometry
        prof_obj = self.catalog.get_profile(prof)
        if prof_obj and hasattr(prof_obj, "dimensions"):
            d = prof_obj.dimensions.d
            bf = prof_obj.dimensions.bf
            tf = prof_obj.dimensions.tf
            tw = prof_obj.dimensions.tw
        else:
            d = 300.0
            bf = 150.0
            tf = 10.0
            tw = 6.0

        return MemberInfo(
            id=m_id,
            guid=guid,
            name=name,
            element_type=m_type,
            profile=prof,
            material=mat,
            start_point=sp_pt,
            end_point=ep_pt,
            center_point=cnt_pt,
            length=length,
            depth=d,
            flange_width=bf,
            flange_thick=tf,
            web_thick=tw,
            raw_object=raw
        )

    def _point_segment_distance(
        self,
        point: Tuple[float, float, float],
        seg_start: Tuple[float, float, float],
        seg_end: Tuple[float, float, float]
    ) -> Tuple[float, Tuple[float, float, float], float]:
        """
        Computes minimum Euclidean distance from point to a 3D line segment.
        Returns (distance, projected_point, parametric_t).
        """
        px, py, pz = point
        x1, y1, z1 = seg_start
        x2, y2, z2 = seg_end
        dx = x2 - x1
        dy = y2 - y1
        dz = z2 - z1
        l2 = dx*dx + dy*dy + dz*dz

        if l2 < 1e-6:
            proj = (x1, y1, z1)
            dist = math.dist(point, proj)
            return dist, proj, 0.0

        t = max(0.0, min(1.0, ((px - x1)*dx + (py - y1)*dy + (pz - z1)*dz) / l2))
        proj = (x1 + t * dx, y1 + t * dy, z1 + t * dz)
        dist = math.dist(point, proj)
        return dist, proj, t

    # -------------------------------------------------------------------------
    # Component 1004 & 1042: Baseplate Generation
    # -------------------------------------------------------------------------

    def generate_baseplate_1004(
        self,
        column: MemberInfo,
        plate_thickness: float = 25.0,
        plate_extension: float = 80.0,
        anchor_bolt_dia: float = 24.0,
        anchor_grade: str = "F1554-36",
        axial_load_kn: float = 350.0,
        use_stiffeners: bool = False
    ) -> GeneratedConnection:
        """
        Generates standard Tekla Baseplate Component 1004 (or 1042 with stiffeners).
        Includes base plate, 4 anchor bolts (2x2 array), perimeter welds, and AISC bearing checks.
        """
        conn_num = TeklaComponentType.STIFFENED_BASEPLATE_1042 if use_stiffeners else TeklaComponentType.BASEPLATE_1004
        conn_name = "Stiffened Base Plate (1042)" if use_stiffeners else "Base Plate (1004)"

        # Base point is the lower point of the column
        base_pt = column.start_point if column.start_point[2] <= column.end_point[2] else column.end_point
        bx, by, bz = base_pt

        # Dimension base plate
        plate_w = math.ceil((column.flange_width + 2 * plate_extension) / 10.0) * 10.0
        plate_h = math.ceil((column.depth + 2 * plate_extension) / 10.0) * 10.0

        # Bolt pattern (2 rows x 2 cols)
        anchor_gauge = max(100.0, plate_w - 2 * 50.0)
        anchor_pitch = max(100.0, plate_h - 2 * 50.0)

        edge_x = (plate_w - anchor_gauge) / 2.0
        edge_y = (plate_h - anchor_pitch) / 2.0

        bp_conn = Baseplate(
            column_depth=column.depth,
            column_bf=column.flange_width,
            plate_length=plate_h,
            plate_width=plate_w,
            plate_thickness=plate_thickness,
            anchor_bolt_diameter=anchor_bolt_dia,
            anchor_bolt_grade=anchor_grade,
            anchor_rows=2,
            anchor_cols=2,
            anchor_gauge=anchor_gauge,
            anchor_pitch=anchor_pitch
        )
        bp_conn.generate()

        bearing_pressure = bp_conn.calculate_bearing_pressure(axial_load_kn)
        req_thickness = bp_conn.calculate_plate_thickness_required(axial_load_kn)

        plates_list: List[Dict[str, Any]] = []

        # 1. Main Baseplate
        main_bp = {
            "id": self._next_plate_id,
            "guid": f"bp-main-{column.id}-{self._next_conn_id}",
            "name": f"Base Plate {plate_w:.0f}x{plate_h:.0f}x{plate_thickness:.0f}",
            "type": "PLATE",
            "profile": f"PL{plate_thickness:.0f}*{plate_w:.0f}*{plate_h:.0f}",
            "material": self.default_plate_material,
            "class": "4",
            "cx": bx,
            "cy": by,
            "cz": bz - plate_thickness / 2.0,
            "dx": plate_w,
            "dy": plate_h,
            "dz": plate_thickness,
            "parent_id": column.id
        }
        plates_list.append(main_bp)
        self._next_plate_id += 1

        # 2. Stiffener Gussets (Component 1042)
        if use_stiffeners:
            gusset_thick = 10.0
            gusset_h = min(200.0, column.depth * 0.6)
            gusset_w = max(60.0, (plate_w - column.flange_width) / 2.0 + 30.0)

            # 4 gussets around column flanges and web
            gusset_offsets = [
                (bx + column.flange_width / 2.0 + gusset_w / 2.0, by, bz + gusset_h / 2.0, gusset_w, gusset_thick, gusset_h),
                (bx - column.flange_width / 2.0 - gusset_w / 2.0, by, bz + gusset_h / 2.0, gusset_w, gusset_thick, gusset_h),
                (bx, by + column.depth / 2.0 + gusset_w / 2.0, bz + gusset_h / 2.0, gusset_thick, gusset_w, gusset_h),
                (bx, by - column.depth / 2.0 - gusset_w / 2.0, bz + gusset_h / 2.0, gusset_thick, gusset_w, gusset_h),
            ]
            for i, (gx, gy, gz, gdx, gdy, gdz) in enumerate(gusset_offsets):
                plates_list.append({
                    "id": self._next_plate_id,
                    "guid": f"bp-gusset-{column.id}-{i+1}",
                    "name": f"Base Stiffener PL{gusset_thick:.0f}x{gusset_w:.0f}x{gusset_h:.0f}",
                    "type": "PLATE",
                    "profile": f"PL{gusset_thick:.0f}*{gusset_w:.0f}*{gusset_h:.0f}",
                    "material": self.default_plate_material,
                    "class": "5",
                    "cx": gx,
                    "cy": gy,
                    "cz": gz,
                    "dx": gdx,
                    "dy": gdy,
                    "dz": gdz,
                    "parent_id": column.id
                })
                self._next_plate_id += 1

        bolts_list = [{
            "diameter": anchor_bolt_dia,
            "grade": anchor_grade,
            "hole_diameter": anchor_bolt_dia + 3.0,
            "rows": 2,
            "columns": 2,
            "gauge": anchor_gauge,
            "pitch": anchor_pitch,
            "edge_distance_x": edge_x,
            "edge_distance_y": edge_y,
            "positions": [
                (bx - anchor_gauge / 2.0, by - anchor_pitch / 2.0, bz),
                (bx + anchor_gauge / 2.0, by - anchor_pitch / 2.0, bz),
                (bx - anchor_gauge / 2.0, by + anchor_pitch / 2.0, bz),
                (bx + anchor_gauge / 2.0, by + anchor_pitch / 2.0, bz)
            ]
        }]

        welds_list = [
            {
                "weld_type": "FILLET",
                "size": max(6.0, column.flange_thick - 2.0),
                "location": "AROUND",
                "length": 2 * (column.flange_width + column.depth),
                "strength_per_mm": WeldDefinition(size=6.0).strength_per_mm
            }
        ]

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-bp-{column.id}-{self._next_conn_id}",
            component_number=int(conn_num),
            component_name=conn_name,
            intersection_type=IntersectionType.COLUMN_BASE.value,
            primary_member_id=column.id,
            secondary_member_id=None,
            location=base_pt,
            plates=plates_list,
            bolts=bolts_list,
            welds=welds_list,
            engineering_checks={
                "bearing_pressure_mpa": round(bearing_pressure, 3),
                "required_thickness_mm": round(req_thickness, 2),
                "actual_thickness_mm": plate_thickness,
                "is_thickness_adequate": plate_thickness >= req_thickness,
                "axial_load_kn": axial_load_kn
            },
            attributes={
                "plate_width": plate_w,
                "plate_height": plate_h,
                "plate_thickness": plate_thickness,
                "anchor_bolt_diameter": anchor_bolt_dia,
                "has_stiffeners": use_stiffeners
            }
        )
        self._next_conn_id += 1
        return conn

    # -------------------------------------------------------------------------
    # Component 146 & 144: Shear Tab / Fin Plate Generation
    # -------------------------------------------------------------------------

    def generate_shear_tab_146(
        self,
        primary_member: MemberInfo,
        secondary_beam: MemberInfo,
        connection_point: Tuple[float, float, float],
        intersection_type: IntersectionType = IntersectionType.BEAM_TO_COLUMN_FLANGE,
        plate_thickness: float = 10.0,
        plate_width: float = 110.0,
        bolt_diameter: float = 20.0,
        bolt_grade: str = "A325",
        bolt_pitch: float = 75.0,
        bolt_edge_dist: float = 40.0,
        clearance_gap: float = 10.0,
        bolt_rows: Optional[int] = None
    ) -> GeneratedConnection:
        """
        Generates standard Tekla Shear Tab Component 146 (Fin Plate).
        Welded to supporting primary column/beam, bolted to incoming secondary beam web.
        Includes bolt cluster calculation and AISC shear yielding & block shear checks.
        Applies Tekla parametric clearance gap (10mm default) cutting back the secondary beam.
        """
        if bolt_rows is not None:
            num_bolts = max(1, bolt_rows)
        else:
            # Determine number of bolt rows based on secondary beam depth
            available_web_depth = max(100.0, secondary_beam.depth - 2 * secondary_beam.flange_thick - 30.0)
            num_bolts = max(2, min(8, int(available_web_depth / bolt_pitch)))

        plate_depth = (num_bolts - 1) * bolt_pitch + 2 * bolt_edge_dist
        st_conn = ShearTab(
            beam_depth=secondary_beam.depth,
            beam_tw=secondary_beam.web_thick,
            plate_depth=plate_depth,
            plate_thickness=plate_thickness,
            plate_length=plate_width,
            bolt_diameter=bolt_diameter,
            bolt_rows=num_bolts,
            bolt_pitch=bolt_pitch
        )

        shear_cap = st_conn.shear_capacity(fy=355.0)
        block_shear_cap = st_conn.block_shear_capacity(fu=490.0, fy=355.0)
        single_bolt_shear = BoltPattern(bolt_diameter=bolt_diameter, rows=num_bolts).shear_capacity_per_bolt()
        total_bolt_shear = single_bolt_shear * num_bolts

        px, py, pz = connection_point

        # Calculate Tekla erection clearance gap cutback for secondary beam
        cutback_length = 0.0
        fitted_pt = None
        if secondary_beam and secondary_beam.start_point and secondary_beam.end_point:
            sp = secondary_beam.start_point
            ep = secondary_beam.end_point
            dx_b = ep[0] - sp[0]
            dy_b = ep[1] - sp[1]
            dz_b = ep[2] - sp[2]
            len_b = math.sqrt(dx_b**2 + dy_b**2 + dz_b**2)
            if len_b > 1e-4:
                ux, uy, uz = dx_b / len_b, dy_b / len_b, dz_b / len_b
                dist_sp = math.sqrt((px - sp[0])**2 + (py - sp[1])**2 + (pz - sp[2])**2)
                dist_ep = math.sqrt((px - ep[0])**2 + (py - ep[1])**2 + (pz - ep[2])**2)
                if dist_sp <= dist_ep:
                    fitted_pt = (px + clearance_gap * ux, py + clearance_gap * uy, pz + clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - sp[0])**2 + (fitted_pt[1] - sp[1])**2 + (fitted_pt[2] - sp[2])**2)
                else:
                    fitted_pt = (px - clearance_gap * ux, py - clearance_gap * uy, pz - clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - ep[0])**2 + (fitted_pt[1] - ep[1])**2 + (fitted_pt[2] - ep[2])**2)

        # Calculate plate orientation and position
        plate_obj = {
            "id": self._next_plate_id,
            "guid": f"finplate-{primary_member.id}-{secondary_beam.id}-{self._next_conn_id}",
            "name": f"Fin Plate PL{plate_thickness:.0f}*{plate_width:.0f}*{plate_depth:.0f}",
            "type": "PLATE",
            "profile": f"PL{plate_thickness:.0f}*{plate_width:.0f}*{plate_depth:.0f}",
            "material": self.default_plate_material,
            "class": "3",
            "cx": px,
            "cy": py,
            "cz": pz,
            "dx": plate_width,
            "dy": plate_thickness,
            "dz": plate_depth,
            "parent_id": primary_member.id
        }
        self._next_plate_id += 1

        bolt_positions = []
        for r in range(num_bolts):
            bz = (pz - plate_depth / 2.0) + bolt_edge_dist + r * bolt_pitch
            bolt_positions.append((px + plate_width / 2.0 - bolt_edge_dist, py, bz))

        bolts_list = [{
            "diameter": bolt_diameter,
            "grade": bolt_grade,
            "hole_diameter": bolt_diameter + 2.0,
            "rows": num_bolts,
            "columns": 1,
            "pitch": bolt_pitch,
            "edge_distance": bolt_edge_dist,
            "positions": bolt_positions,
            "single_bolt_shear_kn": round(single_bolt_shear, 2),
            "total_bolt_shear_kn": round(total_bolt_shear, 2)
        }]

        welds_list = [{
            "weld_type": "FILLET",
            "size": max(self.default_weld_size, plate_thickness - 2.0),
            "length": plate_depth,
            "location": "BOTH_SIDES",
            "strength_per_mm": WeldDefinition(size=max(self.default_weld_size, plate_thickness - 2.0)).strength_per_mm
        }]

        # Beam cope if secondary beam intersects primary beam top flange
        copes = None
        if intersection_type == IntersectionType.BEAM_TO_BEAM:
            copes = {
                "top": max(25.0, primary_member.flange_thick + 15.0),
                "bottom": 0.0,
                "length": max(50.0, primary_member.flange_width / 2.0 + 10.0)
            }

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-sheartab-{primary_member.id}-{secondary_beam.id}-{self._next_conn_id}",
            component_number=int(TeklaComponentType.SHEAR_TAB_146),
            component_name="Shear Tab / Fin Plate (146)",
            intersection_type=intersection_type.value,
            primary_member_id=primary_member.id,
            secondary_member_id=secondary_beam.id,
            location=connection_point,
            plates=[plate_obj],
            bolts=bolts_list,
            welds=welds_list,
            copes=copes,
            clearance_gap=clearance_gap,
            fitted_secondary_endpoint=fitted_pt,
            cutback_length=round(cutback_length, 2),
            engineering_checks={
                "shear_yielding_capacity_kn": round(shear_cap, 2),
                "block_shear_capacity_kn": round(block_shear_cap, 2),
                "bolt_shear_capacity_kn": round(total_bolt_shear, 2),
                "design_shear_capacity_kn": round(min(shear_cap, block_shear_cap, total_bolt_shear), 2)
            },
            attributes={
                "plate_depth": plate_depth,
                "plate_width": plate_width,
                "plate_thickness": plate_thickness,
                "bolt_rows": num_bolts,
                "bolt_diameter": bolt_diameter,
                "clearance_gap": clearance_gap,
                "cutback_length_mm": round(cutback_length, 2),
                "fitted_endpoint": list(fitted_pt) if fitted_pt else None
            }
        )
        self._next_conn_id += 1
        return conn


    # -------------------------------------------------------------------------
    # Component 141: Clip Angle Connection Generation
    # -------------------------------------------------------------------------

    def generate_clip_angle_141(
        self,
        primary_member: MemberInfo,
        secondary_beam: MemberInfo,
        connection_point: Tuple[float, float, float],
        intersection_type: IntersectionType = IntersectionType.BEAM_TO_COLUMN_FLANGE,
        angle_profile: str = "L100*100*10",
        bolt_diameter: float = 20.0,
        bolt_grade: str = "A325",
        bolt_pitch: float = 75.0,
        clearance_gap: float = 10.0
    ) -> GeneratedConnection:
        """
        Generates standard Tekla Clip Angle Component 141 (Double Web Angles).
        Two angle profiles bolted to beam web and support member.
        Applies Tekla parametric clearance gap (10mm default) cutting back the secondary beam.
        """
        available_depth = max(100.0, secondary_beam.depth - 2 * secondary_beam.flange_thick - 30.0)
        num_bolts = max(2, min(6, int(available_depth / bolt_pitch)))
        angle_len = (num_bolts - 1) * bolt_pitch + 2 * 40.0

        px, py, pz = connection_point
        tw = secondary_beam.web_thick

        # Calculate Tekla erection clearance gap cutback for secondary beam
        cutback_length = 0.0
        fitted_pt = None
        if secondary_beam and secondary_beam.start_point and secondary_beam.end_point:
            sp = secondary_beam.start_point
            ep = secondary_beam.end_point
            dx_b = ep[0] - sp[0]
            dy_b = ep[1] - sp[1]
            dz_b = ep[2] - sp[2]
            len_b = math.sqrt(dx_b**2 + dy_b**2 + dz_b**2)
            if len_b > 1e-4:
                ux, uy, uz = dx_b / len_b, dy_b / len_b, dz_b / len_b
                dist_sp = math.sqrt((px - sp[0])**2 + (py - sp[1])**2 + (pz - sp[2])**2)
                dist_ep = math.sqrt((px - ep[0])**2 + (py - ep[1])**2 + (pz - ep[2])**2)
                if dist_sp <= dist_ep:
                    fitted_pt = (px + clearance_gap * ux, py + clearance_gap * uy, pz + clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - sp[0])**2 + (fitted_pt[1] - sp[1])**2 + (fitted_pt[2] - sp[2])**2)
                else:
                    fitted_pt = (px - clearance_gap * ux, py - clearance_gap * uy, pz - clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - ep[0])**2 + (fitted_pt[1] - ep[1])**2 + (fitted_pt[2] - ep[2])**2)

        plates_list = [
            {
                "id": self._next_plate_id,
                "guid": f"clip-angle-left-{self._next_conn_id}",
                "name": f"Clip Angle Left ({angle_profile})",
                "type": "PLATE",
                "profile": angle_profile,
                "material": self.default_plate_material,
                "class": "5",
                "cx": px,
                "cy": py - tw / 2.0 - 5.0,
                "cz": pz,
                "dx": 100.0,
                "dy": 10.0,
                "dz": angle_len,
                "parent_id": secondary_beam.id
            },
            {
                "id": self._next_plate_id + 1,
                "guid": f"clip-angle-right-{self._next_conn_id}",
                "name": f"Clip Angle Right ({angle_profile})",
                "type": "PLATE",
                "profile": angle_profile,
                "material": self.default_plate_material,
                "class": "5",
                "cx": px,
                "cy": py + tw / 2.0 + 5.0,
                "cz": pz,
                "dx": 100.0,
                "dy": 10.0,
                "dz": angle_len,
                "parent_id": secondary_beam.id
            }
        ]
        self._next_plate_id += 2

        bolt_cap = BoltPattern(bolt_diameter=bolt_diameter, rows=num_bolts).shear_capacity_per_bolt()
        web_bolt_cap = 2.0 * bolt_cap * num_bolts

        bolts_list = [
            {
                "type": "BEAM_WEB_BOLTS",
                "diameter": bolt_diameter,
                "grade": bolt_grade,
                "rows": num_bolts,
                "columns": 1,
                "pitch": bolt_pitch,
                "shear_plane": "DOUBLE_SHEAR",
                "capacity_kn": round(web_bolt_cap, 2)
            },
            {
                "type": "SUPPORT_FLANGE_BOLTS",
                "diameter": bolt_diameter,
                "grade": bolt_grade,
                "rows": num_bolts,
                "columns": 2,
                "pitch": bolt_pitch,
                "gauge": 140.0,
                "capacity_kn": round(bolt_cap * num_bolts * 2, 2)
            }
        ]

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-clipangle-{primary_member.id}-{secondary_beam.id}-{self._next_conn_id}",
            component_number=int(TeklaComponentType.CLIP_ANGLE_141),
            component_name="Clip Angle Connection (141)",
            intersection_type=intersection_type.value,
            primary_member_id=primary_member.id,
            secondary_member_id=secondary_beam.id,
            location=connection_point,
            plates=plates_list,
            bolts=bolts_list,
            welds=[],
            copes=None,
            clearance_gap=clearance_gap,
            fitted_secondary_endpoint=fitted_pt,
            cutback_length=round(cutback_length, 2),
            engineering_checks={
                "web_bolt_double_shear_kn": round(web_bolt_cap, 2),
                "support_bolt_shear_kn": round(bolt_cap * num_bolts * 2, 2),
                "angle_length_mm": angle_len
            },
            attributes={
                "angle_profile": angle_profile,
                "bolt_rows": num_bolts,
                "angle_length": angle_len,
                "clearance_gap": clearance_gap,
                "cutback_length_mm": round(cutback_length, 2),
                "fitted_endpoint": list(fitted_pt) if fitted_pt else None
            }
        )
        self._next_conn_id += 1
        return conn

    def generate_end_plate_144(
        self,
        primary_member: MemberInfo,
        secondary_beam: MemberInfo,
        connection_point: Tuple[float, float, float],
        intersection_type: IntersectionType = IntersectionType.BEAM_TO_COLUMN_FLANGE,
        plate_thickness: float = 20.0,
        plate_width: float = 200.0,
        bolt_diameter: float = 20.0,
        bolt_grade: str = "A325",
        bolt_pitch: float = 75.0,
        clearance_gap: float = 10.0,
        is_extended: bool = True
    ) -> GeneratedConnection:
        """
        Generates standard Tekla Bolted End Plate Component 144 (Moment / Shear Connection).
        Shop-welded to the cut secondary beam end and site-bolted to the supporting member flange/web.
        Applies Tekla parametric clearance gap (10mm default) cutting back the secondary beam.
        """
        px, py, pz = connection_point

        # Calculate Tekla erection clearance gap cutback for secondary beam
        cutback_length = 0.0
        fitted_pt = None
        if secondary_beam and secondary_beam.start_point and secondary_beam.end_point:
            sp = secondary_beam.start_point
            ep = secondary_beam.end_point
            dx_b = ep[0] - sp[0]
            dy_b = ep[1] - sp[1]
            dz_b = ep[2] - sp[2]
            len_b = math.sqrt(dx_b**2 + dy_b**2 + dz_b**2)
            if len_b > 1e-4:
                ux, uy, uz = dx_b / len_b, dy_b / len_b, dz_b / len_b
                dist_sp = math.sqrt((px - sp[0])**2 + (py - sp[1])**2 + (pz - sp[2])**2)
                dist_ep = math.sqrt((px - ep[0])**2 + (py - ep[1])**2 + (pz - ep[2])**2)
                if dist_sp <= dist_ep:
                    fitted_pt = (px + clearance_gap * ux, py + clearance_gap * uy, pz + clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - sp[0])**2 + (fitted_pt[1] - sp[1])**2 + (fitted_pt[2] - sp[2])**2)
                else:
                    fitted_pt = (px - clearance_gap * ux, py - clearance_gap * uy, pz - clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - ep[0])**2 + (fitted_pt[1] - ep[1])**2 + (fitted_pt[2] - ep[2])**2)

        extension = 50.0 if is_extended else 0.0
        plate_height = secondary_beam.depth + 2 * extension

        ep_helper = Endplate(
            beam_depth=secondary_beam.depth,
            beam_bf=secondary_beam.flange_width,
            beam_tf=secondary_beam.flange_thick,
            beam_tw=secondary_beam.web_thick,
            is_extended=is_extended,
            plate_width=plate_width,
            plate_thickness=plate_thickness,
            extension_length=extension,
            bolt_diameter=bolt_diameter,
            bolt_pitch=bolt_pitch
        )
        ep_data = ep_helper.generate()

        plate_obj = {
            "id": self._next_plate_id,
            "guid": f"endplate-{primary_member.id}-{secondary_beam.id}-{self._next_conn_id}",
            "name": f"End Plate PL{plate_thickness:.0f}*{plate_width:.0f}*{plate_height:.0f}",
            "type": "PLATE",
            "profile": f"PL{plate_thickness:.0f}*{plate_width:.0f}*{plate_height:.0f}",
            "material": self.default_plate_material,
            "class": "4",
            "cx": px,
            "cy": py,
            "cz": pz,
            "dx": plate_thickness,
            "dy": plate_width,
            "dz": plate_height,
            "parent_id": secondary_beam.id
        }
        self._next_plate_id += 1

        bolt_cap = BoltPattern(bolt_diameter=bolt_diameter, rows=4).shear_capacity_per_bolt()
        moment_cap = ep_helper.calculate_moment_capacity(fy_plate=355.0)

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-endplate-{primary_member.id}-{secondary_beam.id}-{self._next_conn_id}",
            component_number=int(TeklaComponentType.END_PLATE_144),
            component_name="End Plate Connection (144)",
            intersection_type=intersection_type.value,
            primary_member_id=primary_member.id,
            secondary_member_id=secondary_beam.id,
            location=connection_point,
            plates=[plate_obj],
            bolts=ep_data.get("bolts", []),
            welds=ep_data.get("welds", []),
            clearance_gap=clearance_gap,
            fitted_secondary_endpoint=fitted_pt,
            cutback_length=round(cutback_length, 2),
            engineering_checks={
                "moment_capacity_knm": round(moment_cap, 2),
                "bolt_shear_capacity_kn": round(bolt_cap * 8, 2),
                "plate_thickness_mm": plate_thickness
            },
            attributes={
                "plate_thickness": plate_thickness,
                "plate_width": plate_width,
                "plate_height": plate_height,
                "is_extended": is_extended,
                "clearance_gap": clearance_gap,
                "cutback_length_mm": round(cutback_length, 2),
                "fitted_endpoint": list(fitted_pt) if fitted_pt else None
            }
        )
        self._next_conn_id += 1
        return conn

    # -------------------------------------------------------------------------
    # Component 142: Two-Sided Moment Endplate Generation
    # -------------------------------------------------------------------------

    def generate_moment_endplate_142(
        self,
        primary_column: MemberInfo,
        secondary_beam: MemberInfo,
        connection_point: Tuple[float, float, float],
        intersection_type: IntersectionType = IntersectionType.BEAM_TO_COLUMN_FLANGE,
        plate_thickness: float = 25.0,
        plate_width: Optional[float] = None,
        extension_length: float = 65.0,
        bolt_diameter: float = 24.0,
        bolt_gauge: float = 120.0,
        bolt_pitch: float = 80.0,
        clearance_gap: float = 10.0,
        has_continuity_plates: bool = True,
        continuity_plate_thickness: float = 16.0,
    ) -> GeneratedConnection:
        """
        Generates Tekla Component 142 (Beam to Column Moment Endplate Connection).
        Provides full moment connection per AISC Design Guide 4 & Eurocode 3 EN 1993-1-8.
        Includes:
        - Extended 4-bolt / 8-bolt moment endplate
        - High-strength moment bolts (e.g. M24 / 1" A325)
        - Column web continuity stiffeners aligned with top & bottom beam flanges
        - Beam flange CJP groove welds and web fillet welds
        - Erection clearance gap cutback on the secondary beam
        - AISC Table 7-15 Wrench Socket Clearance verification
        """
        px, py, pz = connection_point
        p_w = plate_width or max(220.0, secondary_beam.flange_width + 20.0)

        # Calculate beam cutback
        cutback_length = 0.0
        fitted_pt = None
        if secondary_beam and secondary_beam.start_point and secondary_beam.end_point:
            sp = secondary_beam.start_point
            ep = secondary_beam.end_point
            dx_b = ep[0] - sp[0]
            dy_b = ep[1] - sp[1]
            dz_b = ep[2] - sp[2]
            len_b = math.sqrt(dx_b**2 + dy_b**2 + dz_b**2)
            if len_b > 1e-4:
                ux, uy, uz = dx_b / len_b, dy_b / len_b, dz_b / len_b
                dist_sp = math.sqrt((px - sp[0])**2 + (py - sp[1])**2 + (pz - sp[2])**2)
                dist_ep = math.sqrt((px - ep[0])**2 + (py - ep[1])**2 + (pz - ep[2])**2)
                if dist_sp <= dist_ep:
                    fitted_pt = (px + clearance_gap * ux, py + clearance_gap * uy, pz + clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - sp[0])**2 + (fitted_pt[1] - sp[1])**2 + (fitted_pt[2] - sp[2])**2)
                else:
                    fitted_pt = (px - clearance_gap * ux, py - clearance_gap * uy, pz - clearance_gap * uz)
                    cutback_length = math.sqrt((fitted_pt[0] - ep[0])**2 + (fitted_pt[1] - ep[1])**2 + (fitted_pt[2] - ep[2])**2)

        m_helper = MomentEndplate(
            beam_depth=secondary_beam.depth,
            beam_bf=secondary_beam.flange_width,
            beam_tf=secondary_beam.flange_thick,
            beam_tw=secondary_beam.web_thick,
            column_depth=primary_column.depth,
            column_bf=primary_column.flange_width,
            column_tf=primary_column.flange_thick,
            column_tw=primary_column.web_thick,
            plate_thickness=plate_thickness,
            plate_width=p_w,
            extension_length=extension_length,
            bolt_diameter=bolt_diameter,
            bolt_gauge=bolt_gauge,
            bolt_pitch=bolt_pitch,
            has_continuity_plates=has_continuity_plates,
            continuity_plate_thickness=continuity_plate_thickness
        )
        m_data = m_helper.generate()
        moment_cap = m_helper.calculate_moment_capacity()

        plate_h = m_helper.plate_height
        plates_list = []

        # 1. Moment Endplate
        endplate_obj = {
            "id": self._next_plate_id,
            "guid": f"moment-endplate-{primary_column.id}-{secondary_beam.id}-{self._next_conn_id}",
            "name": f"Moment Endplate PL{plate_thickness:.0f}*{p_w:.0f}*{plate_h:.0f}",
            "type": "PLATE",
            "profile": f"PL{plate_thickness:.0f}*{p_w:.0f}*{plate_h:.0f}",
            "material": self.default_plate_material,
            "class": "6",
            "cx": px, "cy": py, "cz": pz,
            "dx": plate_thickness, "dy": p_w, "dz": plate_h,
            "parent_id": secondary_beam.id
        }
        plates_list.append(endplate_obj)
        self._next_plate_id += 1

        # 2. Continuity Stiffeners inside Column Web (opposite beam top and bottom flanges)
        if has_continuity_plates:
            stiff_w = max(40.0, (primary_column.flange_width - primary_column.web_thick) / 2.0 - 25.0)
            stiff_h = max(60.0, primary_column.depth - 2 * primary_column.flange_thick - 50.0)
            for i in range(4):
                side_sign = 1 if i % 2 == 0 else -1
                flange_offset = (secondary_beam.depth / 2.0) if i < 2 else -(secondary_beam.depth / 2.0)
                stiff_obj = {
                    "id": self._next_plate_id,
                    "guid": f"cont-stiff-{primary_column.id}-{self._next_conn_id}-{i+1}",
                    "name": f"Continuity Stiffener PL{continuity_plate_thickness:.0f}*{stiff_w:.0f}*{stiff_h:.0f}",
                    "type": "PLATE",
                    "profile": f"PL{continuity_plate_thickness:.0f}*{stiff_w:.0f}*{stiff_h:.0f}",
                    "material": self.default_plate_material,
                    "class": "5",
                    "cx": px + side_sign * (primary_column.web_thick / 2.0 + stiff_w / 2.0),
                    "cy": py,
                    "cz": pz + flange_offset,
                    "dx": stiff_w,
                    "dy": continuity_plate_thickness,
                    "dz": stiff_h,
                    "parent_id": primary_column.id
                }
                plates_list.append(stiff_obj)
                self._next_plate_id += 1

        # 3. Bolt Pattern & AISC Table 7-15 Clearance Check
        bp = m_data["bolts"][0]
        bolt_positions = bp.get_positions()
        obstacles = [
            {"name": "Beam Top Flange", "y": secondary_beam.depth / 2.0},
            {"name": "Beam Bottom Flange", "y": -secondary_beam.depth / 2.0}
        ]
        clearance_report = WrenchClearanceValidator.validate_bolt_pattern(
            bolt_positions=bolt_positions,
            bolt_diameter=bolt_diameter,
            plate_bounds=(-p_w / 2.0, -plate_h / 2.0, p_w / 2.0, plate_h / 2.0),
            obstacles=obstacles
        )

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-moment-endplate-{primary_column.id}-{secondary_beam.id}-{self._next_conn_id}",
            component_number=int(TeklaComponentType.MOMENT_ENDPLATE_142),
            component_name="Two-Sided Moment Endplate (142)",
            intersection_type=intersection_type.value,
            primary_member_id=primary_column.id,
            secondary_member_id=secondary_beam.id,
            location=connection_point,
            plates=plates_list,
            bolts=m_data.get("bolts", []),
            welds=m_data.get("welds", []),
            clearance_gap=clearance_gap,
            fitted_secondary_endpoint=fitted_pt,
            cutback_length=round(cutback_length, 2),
            engineering_checks={
                "moment_capacity_knm": moment_cap,
                "bolt_count": bp.total_bolts,
                "has_continuity_plates": has_continuity_plates,
                "continuity_plate_count": 4 if has_continuity_plates else 0,
                "is_wrench_constructible": clearance_report.is_constructible,
                "clearance_report": clearance_report.to_dict(),
            },
            attributes={
                "plate_thickness": plate_thickness,
                "plate_width": p_w,
                "plate_height": plate_h,
                "extension_length": extension_length,
                "has_continuity_plates": has_continuity_plates,
                "continuity_plate_thickness": continuity_plate_thickness,
                "cutback_length_mm": round(cutback_length, 2),
                "fitted_endpoint": list(fitted_pt) if fitted_pt else None
            }
        )
        self._next_conn_id += 1
        return conn

    # -------------------------------------------------------------------------
    # Component 77: Beam and Column Splice Generation
    # -------------------------------------------------------------------------

    def generate_splice_77(
        self,
        primary_member: MemberInfo,
        secondary_member: MemberInfo,
        location_point: Tuple[float, float, float],
        splice_type: str = "COLUMN_SPLICE",
        erection_gap: float = 6.0,
        bolt_diameter: float = 20.0,
        flange_plate_thickness: float = 12.0,
        web_plate_thickness: float = 10.0,
        flange_plate_length: float = 400.0,
        web_plate_length: float = 300.0,
    ) -> GeneratedConnection:
        """
        Generates Tekla Component 77 (Beam and Column Splice Connection).
        Splices two colinear or near-colinear members with:
        - Flange splice plates (top & bottom or left & right)
        - Double web splice plates
        - Automatic filler plates for depth and flange thickness transitions
        - Fastener wrench clearance verification
        """
        lx, ly, lz = location_point

        splice_helper = SpliceConnection(
            splice_type=splice_type,
            primary_depth=primary_member.depth,
            primary_bf=primary_member.flange_width,
            primary_tf=primary_member.flange_thick,
            primary_tw=primary_member.web_thick,
            secondary_depth=secondary_member.depth,
            secondary_bf=secondary_member.flange_width,
            secondary_tf=secondary_member.flange_thick,
            secondary_tw=secondary_member.web_thick,
            erection_gap=erection_gap,
            bolt_diameter=bolt_diameter,
            flange_plate_thickness=flange_plate_thickness,
            web_plate_thickness=web_plate_thickness,
            flange_plate_length=flange_plate_length,
            web_plate_length=web_plate_length
        )
        splice_data = splice_helper.generate()
        moment_cap = splice_helper.calculate_moment_capacity()
        shear_cap = splice_helper.calculate_shear_capacity()

        plates_list = []
        flange_w = min(primary_member.flange_width, secondary_member.flange_width) * 0.9
        web_h = max(60.0, min(primary_member.depth, secondary_member.depth) - 2 * max(primary_member.flange_thick, secondary_member.flange_thick) - 20.0)

        # 1. Flange Splice Plates (2 plates)
        for i in range(2):
            sign = 1 if i == 0 else -1
            flange_z_offset = sign * (primary_member.depth / 2.0 + flange_plate_thickness / 2.0)
            fp_obj = {
                "id": self._next_plate_id,
                "guid": f"flange-splice-{primary_member.id}-{secondary_member.id}-{self._next_conn_id}-{i+1}",
                "name": f"Flange Splice Plate PL{flange_plate_thickness:.0f}*{flange_w:.0f}*{flange_plate_length:.0f}",
                "type": "PLATE",
                "profile": f"PL{flange_plate_thickness:.0f}*{flange_w:.0f}*{flange_plate_length:.0f}",
                "material": self.default_plate_material,
                "class": "7",
                "cx": lx, "cy": ly, "cz": lz + flange_z_offset,
                "dx": flange_plate_length, "dy": flange_w, "dz": flange_plate_thickness,
                "parent_id": primary_member.id
            }
            plates_list.append(fp_obj)
            self._next_plate_id += 1

        # 2. Web Splice Plates (2 plates: both sides of web)
        for i in range(2):
            sign = 1 if i == 0 else -1
            web_y_offset = sign * (primary_member.web_thick / 2.0 + web_plate_thickness / 2.0)
            wp_obj = {
                "id": self._next_plate_id,
                "guid": f"web-splice-{primary_member.id}-{secondary_member.id}-{self._next_conn_id}-{i+1}",
                "name": f"Web Splice Plate PL{web_plate_thickness:.0f}*{web_plate_length:.0f}*{web_h:.0f}",
                "type": "PLATE",
                "profile": f"PL{web_plate_thickness:.0f}*{web_plate_length:.0f}*{web_h:.0f}",
                "material": self.default_plate_material,
                "class": "7",
                "cx": lx, "cy": ly + web_y_offset, "cz": lz,
                "dx": web_plate_length, "dy": web_plate_thickness, "dz": web_h,
                "parent_id": primary_member.id
            }
            plates_list.append(wp_obj)
            self._next_plate_id += 1

        # 3. Filler Plates (if profile depth/flange differs)
        if splice_data.get("has_fillers") and splice_helper.flange_filler_thickness > 0:
            fill_th = splice_helper.flange_filler_thickness
            for i in range(2):
                sign = 1 if i == 0 else -1
                fill_z = sign * (secondary_member.depth / 2.0 + fill_th / 2.0)
                fill_obj = {
                    "id": self._next_plate_id,
                    "guid": f"filler-plate-{primary_member.id}-{secondary_member.id}-{self._next_conn_id}-{i+1}",
                    "name": f"Filler Plate PL{fill_th:.0f}*{flange_w:.0f}*{flange_plate_length/2.0:.0f}",
                    "type": "PLATE",
                    "profile": f"PL{fill_th:.0f}*{flange_w:.0f}*{flange_plate_length/2.0:.0f}",
                    "material": self.default_plate_material,
                    "class": "8",
                    "cx": lx + (flange_plate_length / 4.0), "cy": ly, "cz": lz + fill_z,
                    "dx": flange_plate_length / 2.0, "dy": flange_w, "dz": fill_th,
                    "parent_id": secondary_member.id
                }
                plates_list.append(fill_obj)
                self._next_plate_id += 1

        inter_type = IntersectionType.COLUMN_SPLICE if splice_type == "COLUMN_SPLICE" else IntersectionType.BEAM_SPLICE

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-splice-{primary_member.id}-{secondary_member.id}-{self._next_conn_id}",
            component_number=int(TeklaComponentType.SPLICE_77),
            component_name=f"{'Column' if splice_type == 'COLUMN_SPLICE' else 'Beam'} Splice Connection (77)",
            intersection_type=inter_type.value,
            primary_member_id=primary_member.id,
            secondary_member_id=secondary_member.id,
            location=location_point,
            plates=plates_list,
            bolts=splice_data.get("bolts", []),
            welds=[],
            clearance_gap=erection_gap,
            engineering_checks={
                "moment_capacity_knm": moment_cap,
                "shear_capacity_kn": shear_cap,
                "has_filler_plates": splice_data.get("has_fillers", False),
                "filler_plate_thickness_mm": splice_helper.flange_filler_thickness if splice_data.get("has_fillers") else 0.0
            },
            attributes={
                "splice_type": splice_type,
                "flange_plate_thickness": flange_plate_thickness,
                "web_plate_thickness": web_plate_thickness,
                "erection_gap": erection_gap,
                "has_filler_plates": splice_data.get("has_fillers", False)
            }
        )
        self._next_conn_id += 1
        return conn

    # -------------------------------------------------------------------------
    # Component 1003: Stiffener Generation
    # -------------------------------------------------------------------------

    def generate_stiffener_1003(
        self,
        column_or_beam: MemberInfo,
        location_point: Tuple[float, float, float],
        stiffener_thickness: float = 12.0,
        is_full_depth: bool = True,
        clip_size: float = 25.0,
        both_sides: bool = True
    ) -> GeneratedConnection:
        """
        Generates standard Tekla Stiffener Component 1003 (Flange & Web Stiffeners).
        Generates paired stiffener plates with corner clips for web-flange weld clearances.
        """
        lx, ly, lz = location_point
        stiff_w = max(40.0, (column_or_beam.flange_width - column_or_beam.web_thick) / 2.0 - clip_size)
        if is_full_depth:
            stiff_h = max(60.0, column_or_beam.depth - 2 * column_or_beam.flange_thick - 2 * clip_size)
        else:
            stiff_h = column_or_beam.depth * 0.4

        stiff_helper = Stiffener(
            member_depth=column_or_beam.depth,
            member_bf=column_or_beam.flange_width,
            member_tw=column_or_beam.web_thick,
            member_tf=column_or_beam.flange_thick,
            stiffener_thickness=stiffener_thickness,
            is_full_depth=is_full_depth,
            clip_size=clip_size
        )
        stiff_helper.generate()

        plates_list = []
        # Stiffener Side 1 (Right of web)
        plates_list.append({
            "id": self._next_plate_id,
            "guid": f"stiff-side1-{column_or_beam.id}-{self._next_conn_id}",
            "name": f"Stiffener Plate PL{stiffener_thickness:.0f}*{stiff_w:.0f}*{stiff_h:.0f}",
            "type": "PLATE",
            "profile": f"PL{stiffener_thickness:.0f}*{stiff_w:.0f}*{stiff_h:.0f}",
            "material": self.default_plate_material,
            "class": "5",
            "cx": lx + column_or_beam.web_thick / 2.0 + stiff_w / 2.0,
            "cy": ly,
            "cz": lz,
            "dx": stiff_w,
            "dy": stiffener_thickness,
            "dz": stiff_h,
            "corner_clip": clip_size,
            "parent_id": column_or_beam.id
        })
        self._next_plate_id += 1

        # Stiffener Side 2 (Left of web)
        if both_sides:
            plates_list.append({
                "id": self._next_plate_id,
                "guid": f"stiff-side2-{column_or_beam.id}-{self._next_conn_id}",
                "name": f"Stiffener Plate PL{stiffener_thickness:.0f}*{stiff_w:.0f}*{stiff_h:.0f}",
                "type": "PLATE",
                "profile": f"PL{stiffener_thickness:.0f}*{stiff_w:.0f}*{stiff_h:.0f}",
                "material": self.default_plate_material,
                "class": "5",
                "cx": lx - column_or_beam.web_thick / 2.0 - stiff_w / 2.0,
                "cy": ly,
                "cz": lz,
                "dx": stiff_w,
                "dy": stiffener_thickness,
                "dz": stiff_h,
                "corner_clip": clip_size,
                "parent_id": column_or_beam.id
            })
            self._next_plate_id += 1

        welds_list = [{
            "weld_type": "FILLET",
            "size": max(self.default_weld_size, stiffener_thickness - 2.0),
            "location": "THREE_SIDES",
            "length": stiff_h + 2 * stiff_w,
            "strength_per_mm": WeldDefinition(size=max(self.default_weld_size, stiffener_thickness - 2.0)).strength_per_mm
        }]

        conn = GeneratedConnection(
            connection_id=self._next_conn_id,
            guid=f"tekla-stiffener-{column_or_beam.id}-{self._next_conn_id}",
            component_number=int(TeklaComponentType.STIFFENER_1003),
            component_name="Stiffener (1003)",
            intersection_type=IntersectionType.COLUMN_STIFFENER.value,
            primary_member_id=column_or_beam.id,
            secondary_member_id=None,
            location=location_point,
            plates=plates_list,
            bolts=[],
            welds=welds_list,
            copes=None,
            engineering_checks={
                "stiffener_width_mm": round(stiff_w, 1),
                "stiffener_height_mm": round(stiff_h, 1),
                "corner_clip_mm": clip_size,
                "plate_count": len(plates_list)
            },
            attributes={
                "is_full_depth": is_full_depth,
                "both_sides": both_sides,
                "stiffener_thickness": stiffener_thickness
            }
        )
        self._next_conn_id += 1
        return conn

    # -------------------------------------------------------------------------
    # Full Model Automatic Analysis & Solving
    # -------------------------------------------------------------------------

    def solve_connections(
        self,
        scene_objects: List[Union[Dict[str, Any], StructuralElement]],
        options: Optional[Dict[str, Any]] = None
    ) -> List[GeneratedConnection]:
        """
        Main solver entrypoint:
        1. Analyzes all scene members (columns, beams).
        2. Detects column bases and generates Baseplate Component 1004 / 1042.
        3. Detects beam-to-column intersections and generates Shear Tab Component 146 / Clip Angle 141.
        4. Detects beam-to-beam intersections and generates Shear Tab Component 146 with beam coping.
        5. Identifies moment load locations and generates Column Stiffener Component 1003.
        """
        opts = options or {}
        conn_pref = opts.get("connection_preference", "SHEAR_TAB_146").upper()
        include_stiffeners = opts.get("include_stiffeners", True)
        baseplate_stiffened = opts.get("baseplate_stiffened", False)

        members = [self.normalize_member(obj) for obj in scene_objects]
        columns = [m for m in members if m.is_vertical]
        beams = [m for m in members if not m.is_vertical]

        results: List[GeneratedConnection] = []

        # Find global minimum Z level in model for baseplate detection
        min_z = min((min(m.start_point[2], m.end_point[2]) for m in members), default=0.0)

        # 1. Baseplate Generation (Component 1004 / 1042)
        for col in columns:
            col_min_z = min(col.start_point[2], col.end_point[2])
            # If bottom of column is within tolerance of base level
            if abs(col_min_z - min_z) <= self.tolerance or col_min_z <= 50.0:
                bp_conn = self.generate_baseplate_1004(
                    column=col,
                    plate_thickness=opts.get("baseplate_thickness", 25.0),
                    use_stiffeners=baseplate_stiffened
                )
                results.append(bp_conn)

        # 2. Beam-to-Column Intersections
        for bm in beams:
            for end_idx, end_pt in enumerate([bm.start_point, bm.end_point]):
                for col in columns:
                    dist, proj, t = self._point_segment_distance(end_pt, col.start_point, col.end_point)
                    # Check if beam end reaches column within tolerance
                    reach_tol = self.tolerance + max(col.depth, col.flange_width) / 2.0
                    if dist <= reach_tol and (0.01 <= t <= 0.99 or abs(proj[2] - col.end_point[2]) <= self.tolerance):
                        # Beam frames into column
                        conn_pt = proj

                        # Determine if shear tab or clip angle
                        if "CLIP" in conn_pref or "141" in conn_pref:
                            conn = self.generate_clip_angle_141(
                                primary_member=col,
                                secondary_beam=bm,
                                connection_point=conn_pt,
                                intersection_type=IntersectionType.BEAM_TO_COLUMN_FLANGE
                            )
                        else:
                            conn = self.generate_shear_tab_146(
                                primary_member=col,
                                secondary_beam=bm,
                                connection_point=conn_pt,
                                intersection_type=IntersectionType.BEAM_TO_COLUMN_FLANGE
                            )
                        results.append(conn)

                        # Optional: Add column stiffeners (Component 1003) opposite beam flanges
                        if include_stiffeners:
                            stiff_conn = self.generate_stiffener_1003(
                                column_or_beam=col,
                                location_point=conn_pt,
                                stiffener_thickness=opts.get("stiffener_thickness", 12.0)
                            )
                            results.append(stiff_conn)
                        break

        # 3. Beam-to-Beam Intersections (Secondary beam framing into Primary beam)
        for i, bm_sec in enumerate(beams):
            for end_idx, end_pt in enumerate([bm_sec.start_point, bm_sec.end_point]):
                for j, bm_pri in enumerate(beams):
                    if i == j:
                        continue
                    # Primary beam typically has equal or greater depth
                    if bm_pri.depth >= bm_sec.depth * 0.9:
                        dist, proj, t = self._point_segment_distance(end_pt, bm_pri.start_point, bm_pri.end_point)
                        if dist <= self.tolerance and (0.02 <= t <= 0.98):
                            # Secondary beam framing into primary girder
                            conn_pt = proj
                            if "CLIP" in conn_pref or "141" in conn_pref:
                                conn = self.generate_clip_angle_141(
                                    primary_member=bm_pri,
                                    secondary_beam=bm_sec,
                                    connection_point=conn_pt,
                                    intersection_type=IntersectionType.BEAM_TO_BEAM
                                )
                            else:
                                conn = self.generate_shear_tab_146(
                                    primary_member=bm_pri,
                                    secondary_beam=bm_sec,
                                    connection_point=conn_pt,
                                    intersection_type=IntersectionType.BEAM_TO_BEAM
                                )
                            results.append(conn)
                            break

        return results

    def auto_connect_model(
        self,
        scene_objects: List[Dict[str, Any]],
        connection_preference: str = "SHEAR_TAB_146",
        baseplate_stiffened: bool = False,
        apply_cutbacks: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Solves connections for the model and adds all generated connection sub-elements (plates, gussets)
        directly into the scene_objects list in place.
        If apply_cutbacks=True, applies Tekla clearance gaps by trimming the secondary beams in scene_objects.
        Returns newly created sub-elements.
        """
        conns = self.solve_connections(
            scene_objects,
            options={
                "connection_preference": connection_preference,
                "baseplate_stiffened": baseplate_stiffened
            }
        )

        # Apply beam cutbacks for realistic Tekla erection gaps
        if apply_cutbacks:
            obj_map = {obj.get("id"): obj for obj in scene_objects if "id" in obj}
            for c in conns:
                if c.secondary_member_id and c.fitted_secondary_endpoint and c.secondary_member_id in obj_map:
                    sec_obj = obj_map[c.secondary_member_id]
                    fitted = c.fitted_secondary_endpoint
                    sp = sec_obj.get("start_point")
                    ep = sec_obj.get("end_point")
                    if sp and ep:
                        dist_s = math.dist(sp, c.location)
                        dist_e = math.dist(ep, c.location)
                        if dist_s <= dist_e:
                            sec_obj["start_point"] = fitted
                        else:
                            sec_obj["end_point"] = fitted
                        sec_obj["cx"] = (sec_obj["start_point"][0] + sec_obj["end_point"][0]) / 2.0
                        sec_obj["cy"] = (sec_obj["start_point"][1] + sec_obj["end_point"][1]) / 2.0
                        sec_obj["cz"] = (sec_obj["start_point"][2] + sec_obj["end_point"][2]) / 2.0
                        dist_new = math.dist(sec_obj["start_point"], sec_obj["end_point"])
                        if sec_obj.get("dy", 0) > sec_obj.get("dx", 0):
                            sec_obj["dy"] = dist_new
                        else:
                            sec_obj["dx"] = dist_new

        new_objects: List[Dict[str, Any]] = []
        for c in conns:
            for p in c.plates:
                new_objects.append(p)

        scene_objects.extend(new_objects)
        return new_objects


    def generate_csharp_macros(self, connections: List[GeneratedConnection]) -> str:
        """
        Generates native Tekla Open API C# Macro code for the solved standard components.
        Uses Tekla Structures Connection / Detail classes (Components 1004, 1042, 146, 141, 1003).
        """
        lines = [
            "// ============================================================",
            "//  Tekla Structures Auto-Generated Connections Macro          ",
            f"//  Total Solved Connections: {len(connections)}               ",
            "// ============================================================",
            "using System;",
            "using Tekla.Structures.Model;",
            "using Tekla.Structures.Geometry3d;",
            "",
            "namespace Tekla.Structures.UserMode",
            "{",
            "    public class AutoConnectionsMacro",
            "    {",
            "        [Tekla.Structures.Model.Operations.MacroAttribute]",
            "        public static void Run()",
            "        {",
            "            Model model = new Model();",
            "            if (!model.GetConnectionStatus()) return;",
            ""
        ]

        for i, c in enumerate(connections):
            lx, ly, lz = c.location
            c_num = c.component_number
            c_name = c.component_name
            p_id = c.primary_member_id
            s_id = c.secondary_member_id

            lines.append(f"            // Connection #{i+1}: {c_name} (Comp {c_num})")
            if c_num in (1004, 1042):
                lines.append(f"            Detail det{i+1} = new Detail();")
                lines.append(f"            det{i+1}.Number = {c_num};")
                lines.append(f"            det{i+1}.Name = \"{c_name}\";")
                lines.append(f"            det{i+1}.SetPrimaryObject(new Identifier({p_id}));")
                lines.append(f"            det{i+1}.SetReferencePoint(new Point({lx:.1f}, {ly:.1f}, {lz:.1f}));")
                lines.append(f"            det{i+1}.Insert();")
            elif c_num == 1003:
                lines.append(f"            Detail det{i+1} = new Detail();")
                lines.append(f"            det{i+1}.Number = 1003;")
                lines.append(f"            det{i+1}.Name = \"Stiffener (1003)\";")
                lines.append(f"            det{i+1}.SetPrimaryObject(new Identifier({p_id}));")
                lines.append(f"            det{i+1}.SetReferencePoint(new Point({lx:.1f}, {ly:.1f}, {lz:.1f}));")
                lines.append(f"            det{i+1}.Insert();")
            else:
                lines.append(f"            Connection conn{i+1} = new Connection();")
                lines.append(f"            conn{i+1}.Number = {c_num};")
                lines.append(f"            conn{i+1}.Name = \"{c_name}\";")
                lines.append(f"            conn{i+1}.SetPrimaryObject(new Identifier({p_id}));")
                if s_id is not None:
                    lines.append(f"            conn{i+1}.SetSecondaryObject(new Identifier({s_id}));")
                lines.append(f"            conn{i+1}.Insert();")
            lines.append("")

        lines.extend([
            "            model.CommitChanges();",
            "            Console.WriteLine(\">>> Applied standard Tekla connections successfully!\");",
            "        }",
            "    }",
            "}"
        ])
        return "\n".join(lines)
