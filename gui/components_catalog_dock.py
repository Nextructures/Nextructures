"""
components_catalog_dock.py

Tekla Structures 2022 Style Applications & Components Catalog Side Dock (Ctrl+F).
Features:
- Live search filtering across System Connections, Concrete Components, Stairs & Plugins.
- Tree view categorization.
- 1-Click insertion of Tekla components into active 3D model.
"""

from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QTreeWidget,
    QTreeWidgetItem, QLabel, QPushButton, QHeaderView
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon, QColor


class ComponentsCatalogDock(QDockWidget):
    """
    Tekla Structures 2022 Applications & Components Catalog Side Dock (Ctrl+F).
    """
    component_selected = Signal(dict)
    open_studio_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("Applications & Components Catalog (Ctrl+F)", parent)
        self.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.setMaximumWidth(320)

        self.main_widget = QWidget(self)
        self.layout = QVBoxLayout(self.main_widget)
        self.layout.setContentsMargins(6, 6, 6, 6)
        self.layout.setSpacing(6)

        # Header Search Bar
        self.search_edit = QLineEdit(self.main_widget)
        self.search_edit.setPlaceholderText("Search components (e.g. 144, baseplate, custom)...")
        self.search_edit.textChanged.connect(self._filter_components)
        self.layout.addWidget(self.search_edit)

        # Category Tree Widget
        self.tree = QTreeWidget(self.main_widget)
        self.tree.setHeaderHidden(True)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.layout.addWidget(self.tree)

        # Bottom Studio Button
        self.btn_studio = QPushButton("Custom Component Studio...", self.main_widget)
        self.btn_studio.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 5px;")
        self.btn_studio.clicked.connect(self.open_studio_requested.emit)
        self.layout.addWidget(self.btn_studio)

        self._populate_catalog()
        self.setWidget(self.main_widget)
        self.set_theme_mode("light")

    def _populate_catalog(self) -> None:
        self.tree.clear()
        
        # 1. Recent
        recent_cat = QTreeWidgetItem(self.tree, ["Recent"])
        
        # 2. Ungrouped items
        ungrouped_cat = QTreeWidgetItem(self.tree, ["Ungrouped items"])
        
        # 3. Construction
        construction_cat = QTreeWidgetItem(self.tree, ["Construction"])
        QTreeWidgetItem(construction_cat, ["Concrete stair (90)", "Macro", "Stair 90"])
        QTreeWidgetItem(construction_cat, ["Concrete column (82)", "Macro", "Column 82"])
        
        # 4. Engineering
        engineering_cat = QTreeWidgetItem(self.tree, ["Engineering"])
        QTreeWidgetItem(engineering_cat, ["Load area tool", "Plugin", "LoadArea"])
        QTreeWidgetItem(engineering_cat, ["Wind load generator", "Plugin", "WindLoad"])
        
        # 5. Generic tools
        generic_cat = QTreeWidgetItem(self.tree, ["Generic tools"])
        QTreeWidgetItem(generic_cat, ["Numbering series modifier", "Tool", "NumberingSeries"])
        QTreeWidgetItem(generic_cat, ["Profile converter", "Tool", "ProfileConverter"])
        
        # 6. Steel
        steel_cat = QTreeWidgetItem(self.tree, ["Steel"])
        QTreeWidgetItem(steel_cat, ["Baseplate (1042)", "Joint", "Baseplate 1042"])
        QTreeWidgetItem(steel_cat, ["End plate (144)", "Joint", "Endplate 144"])
        QTreeWidgetItem(steel_cat, ["Shear plate simple (146)", "Joint", "Shear Tab 146"])
        QTreeWidgetItem(steel_cat, ["Clip angle (141)", "Joint", "Clip Angle 141"])
        QTreeWidgetItem(steel_cat, ["Apex haunch (40)", "Joint", "Apex Haunch 40"])
        QTreeWidgetItem(steel_cat, ["Column splice (77)", "Joint", "Column Splice 77"])
        QTreeWidgetItem(steel_cat, ["Gusset plate (11)", "Joint", "Gusset 11"])
        QTreeWidgetItem(steel_cat, ["Beam pre-cambering", "Tool", "BeamCamber"])
        QTreeWidgetItem(steel_cat, ["Rolled plate conical", "Part", "RolledPlate"])
        QTreeWidgetItem(steel_cat, ["Pipe saddle coping (22)", "Joint", "PipeSaddle22"])
        QTreeWidgetItem(steel_cat, ["Protective coating (93)", "Detail", "Coating93"])
        
        # 7. Steel-Specialized
        steel_spec_cat = QTreeWidgetItem(self.tree, ["Steel-Specialized"])
        QTreeWidgetItem(steel_spec_cat, ["Stiffener (1003)", "Joint", "Stiffener 1003"])
        QTreeWidgetItem(steel_spec_cat, ["Tube gusset (20)", "Joint", "Tube Gusset 20"])
        QTreeWidgetItem(steel_spec_cat, ["Steel truss (S78)", "Joint", "Truss S78"])
        QTreeWidgetItem(steel_spec_cat, ["Lattice tower (S37)", "Joint", "LatticeTower S37"])
        QTreeWidgetItem(steel_spec_cat, ["Crane girder & rail (S73)", "Joint", "CraneGirder S73"])
        QTreeWidgetItem(steel_spec_cat, ["Cellular beam (S90)", "Part", "CellularBeam S90"])
        QTreeWidgetItem(steel_spec_cat, ["PEB tapered frame (S53)", "Joint", "PEBFrame S53"])
        QTreeWidgetItem(steel_spec_cat, ["Purlin & girt cleat (102)", "Joint", "PurlinCleat 102"])
        QTreeWidgetItem(steel_spec_cat, ["Roof & wall cladding (S91)", "Detail", "Cladding S91"])
        QTreeWidgetItem(steel_spec_cat, ["Box girder system (S99)", "Part", "BoxGirder S99"])
        QTreeWidgetItem(steel_spec_cat, ["Cable stay anchor (105)", "Detail", "CableStay 105"])
        QTreeWidgetItem(steel_spec_cat, ["Pot bearing (1051)", "Joint", "PotBearing 1051"])
        QTreeWidgetItem(steel_spec_cat, ["Composite shear studs (1010)", "Detail", "ShearStuds 1010"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket node (S76)", "Joint", "OffshoreNode S76"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore heavy pad eye (70)", "Detail", "PadEye 70"])
        QTreeWidgetItem(steel_spec_cat, ["Segmental post-tensioning (S98)", "Joint", "PostTension S98"])
        QTreeWidgetItem(steel_spec_cat, ["Marine fender & bollard (1070)", "Detail", "MarineFender 1070"])
        QTreeWidgetItem(steel_spec_cat, ["Wind turbine tower segment (S93/1093)", "Joint", "WindTower S93"])
        QTreeWidgetItem(steel_spec_cat, ["Blast-resistant wall cladding (S84)", "Detail", "BlastCladding S84"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea suction pile anchor (1079)", "Detail", "SuctionPile 1079"])
        QTreeWidgetItem(steel_spec_cat, ["Substation takeoff gantry (S43)", "Joint", "SubstationGantry S43"])
        QTreeWidgetItem(steel_spec_cat, ["Overland conveyor truss gallery (S95)", "Joint", "ConveyorGallery S95"])
        QTreeWidgetItem(steel_spec_cat, ["Bulk material transfer chute (1072)", "Detail", "TransferChute 1072"])
        QTreeWidgetItem(steel_spec_cat, ["Stacker boom luffing pivot hinge (1084)", "Joint", "StackerHinge 1084"])
        QTreeWidgetItem(steel_spec_cat, ["Vibrating screen heavy support skid (S88)", "Macro", "ScreenSkid S88"])
        QTreeWidgetItem(steel_spec_cat, ["Industrial flue gas stack & strakes (S94)", "Macro", "FlueStack S94"])
        QTreeWidgetItem(steel_spec_cat, ["Guyed communication & flare mast (S39)", "Joint", "GuyedMast S39"])
        QTreeWidgetItem(steel_spec_cat, ["Flue ductwork expansion joint (1088)", "Detail", "ExpansionJoint 1088"])
        QTreeWidgetItem(steel_spec_cat, ["Silo transition ring girder (1095)", "Joint", "SiloRing 1095"])
        QTreeWidgetItem(steel_spec_cat, ["Hydroelectric steel penstock & slip joint (S96)", "Macro", "Penstock S96"])
        QTreeWidgetItem(steel_spec_cat, ["Penstock wye bifurcation branch & sickle (1096)", "Joint", "Bifurcation 1096"])
        QTreeWidgetItem(steel_spec_cat, ["Spillway tainter / radial crest gate (1098)", "Macro", "TainterGate 1098"])
        QTreeWidgetItem(steel_spec_cat, ["Vertical lift roller sluice gate (S87)", "Macro", "RollerGate S87"])
        QTreeWidgetItem(steel_spec_cat, ["Horton spherical pressure vessel & legs (S97)", "Macro", "HortonSphere S97"])
        QTreeWidgetItem(steel_spec_cat, ["Cryogenic LNG full-containment tank (1097)", "Macro", "CryoTank 1097"])
        QTreeWidgetItem(steel_spec_cat, ["API 650 storage tank & floating roof (S86)", "Macro", "Api650Tank S86"])
        QTreeWidgetItem(steel_spec_cat, ["Aluminum geodesic domed roof (1099)", "Macro", "GeodesicDome 1099"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore cantilever flare boom & kingpost (S89)", "Macro", "FlareBoom S89"])
        QTreeWidgetItem(steel_spec_cat, ["Cantilever helideck & safety mesh (1094)", "Macro", "Helideck 1094"])
        QTreeWidgetItem(steel_spec_cat, ["Marine jetty loading trestle pipe rack (S85)", "Macro", "JettyTrestle S85"])
        QTreeWidgetItem(steel_spec_cat, ["Berthing dolphin catwalk gangway (1089)", "Joint", "DolphinCatwalk 1089"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore modular lifting trunnion & pad-eye (S92)", "Macro", "LiftingTrunnion S92"])
        QTreeWidgetItem(steel_spec_cat, ["Topside modular process skid base frame (1091)", "Macro", "ProcessSkid 1091"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore cantilever drilling mast & substructure (S83)", "Macro", "DrillingMast S83"])
        QTreeWidgetItem(steel_spec_cat, ["Marine walk-to-work telescopic gangway (1083)", "Joint", "W2WGangway 1083"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea drilling mudline template & guide base (S81)", "Macro", "SubseaTemplate S81"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore S-Lay pipelay articulated stinger (1092)", "Macro", "SLayStinger 1092"])
        QTreeWidgetItem(steel_spec_cat, ["Deepwater J-Lay tower angle & tensioners (1085)", "Macro", "JLayTower 1085"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea flowline jumper spool & swivel flanges (1086)", "Joint", "FlowlineJumper 1086"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea PLET / PLEM mudmat foundation (S72)", "Macro", "PletPlem S72"])
        QTreeWidgetItem(steel_spec_cat, ["Rigging spreader bar & spreader frame (1081)", "Detail", "SpreaderBar 1081"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea mid-water arch & tether base (1082)", "Macro", "MidwaterArch 1082"])
        QTreeWidgetItem(steel_spec_cat, ["FPSO mooring turret gantry & hawse table (1087)", "Macro", "TurretGantry 1087"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket launch leg runner & barge skidways (S68)", "Macro", "LaunchRunner S68"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline crossing bridge sleeper & mattress (1073)", "Joint", "CrossingSleeper 1073"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore mooring chain fairlead & swivel sheave (1074)", "Detail", "MooringFairlead 1074"])
        QTreeWidgetItem(steel_spec_cat, ["TLP tendon porch & top tie-off connector (1075)", "Macro", "TendonPorch 1075"])
        QTreeWidgetItem(steel_spec_cat, ["Semi-submersible column-to-pontoon node & bulkheads (S65)", "Macro", "SemiNode S65"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline pig launcher / receiver (PLR) skid (1076)", "Macro", "PlrSkid 1076"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind monopile transition piece (TP) connection (S63)", "Macro", "MonopileTP S63"])
        QTreeWidgetItem(steel_spec_cat, ["Marine floating drydock pontoon truss frame (1077)", "Macro", "FloatingDrydock 1077"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea flowline goose-neck spool & collet hub (1078)", "Macro", "ColletSpool 1078"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore spar truss bracing cast node & ring (S62)", "Macro", "SparNode S62"])
        QTreeWidgetItem(steel_spec_cat, ["Floating offshore wind (FOWT) triangular bracing & porch (1080)", "Macro", "FowtPorch 1080"])
        QTreeWidgetItem(steel_spec_cat, ["Port marine crane rail trench & storm pin pocket (S59)", "Macro", "CraneStormPocket S59"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea wellhead protective structure overtrawlable trapeze (S67)", "Macro", "WhpsTrapeze S67"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore spar hull keel trunnion & mid-depth node (1090)", "Macro", "SparKeelTrunnion 1090"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind jacket leg skirt sleeve pile cluster (S61)", "Macro", "SkirtSleeve S61"])
        QTreeWidgetItem(steel_spec_cat, ["Marine quayside Ro-Ro linkspan ramp & pivot hinge (1071)", "Macro", "RoRoLinkspan 1071"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline gravity anchor box & articulated yoke (1069)", "Macro", "GravityAnchor 1069"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore monopod clamp node & friction grip sleeve (S64)", "Macro", "MonopodClamp S64"])
        QTreeWidgetItem(steel_spec_cat, ["Harbor quay wall tie-back rod, waling & deadman (S58)", "Macro", "QuayTieback S58"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea dynamic cable touchdown protection & restrictor (1068)", "Macro", "CableRestrictor 1068"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore TLP tether anchor template & suction collar (S66)", "Macro", "TlpTemplate S66"])
        QTreeWidgetItem(steel_spec_cat, ["Marine GBS caisson ballast cell & cruciform bulkhead (1067)", "Macro", "GbsBallast 1067"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea riser base foundation & articulated porch (S55)", "Macro", "RiserBase S55"])
        QTreeWidgetItem(steel_spec_cat, ["Cable-stayed bridge tower cable saddle & anchor head (1066)", "Macro", "TowerSaddle 1066"])
        QTreeWidgetItem(steel_spec_cat, ["FPSO internal turret mooring bearing collar & support ring girder (1065)", "Macro", "TurretMooring 1065"])
        QTreeWidgetItem(steel_spec_cat, ["Marine deepwater breakwater cellular caisson joint & Jarlan wall (S60)", "Macro", "BreakwaterCaisson S60"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea Christmas tree permanent guide base & gimbal ring (1064)", "Macro", "SubseaTreePGB 1064"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore drilling rotary table substructure & setback truss (S69)", "Macro", "RotarySubstructure S69"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea in-line tee (ILT) skid & valve yoke (1063)", "Macro", "SubseaInLineTee 1063"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore workover rig cantilever skid substructure (S54)", "Macro", "WorkoverRigSkid S54"])
        QTreeWidgetItem(steel_spec_cat, ["Marine floating breakwater wave attenuator pontoon (1062)", "Macro", "FloatingBreakwater 1062"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore substation jacket stabbing cone & grout annulus (S52)", "Macro", "StabbingCone S52"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pig receiver skid & dual Y-piece manifold (1061)", "Macro", "PigReceiverSkid 1061"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore TLP pontoon-to-column ring diaphragm node (S53)", "Macro", "TlpColumnPontoonNode S53"])
        QTreeWidgetItem(steel_spec_cat, ["Marine floating WEC oscillating water column substructure (1059)", "Macro", "FloatingWecOwc 1059"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket J-tube guide clamp & bellmouth node (S51)", "Macro", "JacketJTubeBellmouth S51"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline emergency repair system (EPRS) clamp (1058)", "Macro", "EprsRepairClamp 1058"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore heavy lift modular spreader frame & shackle box (1057)", "Macro", "ModularSpreaderFrame 1057"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore semi-submersible pontoon bracing cast K-node (S48)", "Macro", "SemiBracingKNode S48"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind monopile internal cable hang-off deck node (S47)", "Macro", "MonopileCableHangoff S47"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea ROV tooling deployment basket & skid (1056)", "Macro", "RovToolingBasket 1056"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore floating spar mooring hawse pipe & chain stopper (S46)", "Macro", "SparMooringHawse S46"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind floating substructure tether tensioner porch (1054)", "Macro", "FowtTetherTensioner 1054"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore monopile boat landing fender ladder & shock absorber (S45)", "Macro", "BoatLandingLadder S45"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea suction pile top head bulkhead & padeye hub (1052)", "Macro", "SuctionPileHead 1052"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind jacket pile sleeve & grout annulus (S44)", "Macro", "JacketPileSleeve S44"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline leak repair split-sleeve clamp (1053)", "Macro", "PipelineLeakClamp 1053"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore helideck support truss node & damper mount (S42)", "Macro", "HelideckSupportNode S42"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea mudmat deployment lifting bridle triplate (1050)", "Macro", "MudmatTriplate 1050"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore monopile internal J-tube centralizer clamp (S41)", "Macro", "JTubeCentralizer S41"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline pig catcher trap basket & strainer (1049)", "Macro", "PigCatcher 1049"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket mudmat fold-down flap & strut (S50)", "Macro", "MudmatFlap S50"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea mudmat deployment swivel yoke & bridle hinge (1048)", "Macro", "MudmatSwivelYoke 1048"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore monopile anode cage & grounding boss (S38)", "Macro", "MonopileAnodeCage S38"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline swivel misalignment ring & ball joint (1046)", "Macro", "PipelineSwivelRing 1046"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides seafastening stanchion & grillage tie (S36)", "Macro", "SeafasteningStanchion S36"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea mid-water arch buoyancy tank & saddle clamp (1045)", "Macro", "MidwaterArchBuoyancy 1045"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket access walkway landing platform (S34)", "Macro", "JacketWalkwayLanding S34"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea umbilical termination assembly (UTA) frame (1043)", "Macro", "UmbilicalUTA 1043"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore turbine monopile internal cable deck platform (S49)", "Macro", "TurbineInternalPlatform S49"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline tie-in rigid spool & saddle cradle (1041)", "Macro", "SpoolCradle 1041"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind jacket TP internal monorail crane girder (S33)", "Macro", "TpMonorailCrane S33"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline isolation valve skid & protection cage (1039)", "Macro", "ValveSkid 1039"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides modular flare stack rest platform (S32)", "Macro", "FlareRestPlatform S32"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea flexible jumper vertebrae bend restrictor spine (1038)", "Macro", "VertebraeVBR 1038"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind monopile external work platform & J-tube collar (S30)", "Macro", "MonopileExtPlatform S30"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline pre-commissioning hydrotest cap skid (1037)", "Macro", "HydrotestCap 1037"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides helideck access stair tower & landing (S31)", "Macro", "HelideckStairTower S31"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline DEH piggyback cable guide clamp (1036)", "Macro", "DehPiggybackClamp 1036"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind TP boat landing shock cell fender buffer (S29)", "Macro", "BoatLandingFender S29"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea mudmat retractable mud skirt & relief port (1035)", "Macro", "MudmatRetractableSkirt 1035"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides heavy davit crane pedestal foundation (S28)", "Macro", "DavitCranePedestal S28"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline free span crossing bridge support skid (1034)", "Macro", "CrossingBridge 1034"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind TP internal rest platform & trapdoor (S27)", "Macro", "TpRestPlatform S27"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea umbilical dynamic CPT hang-off collar (1033)", "Macro", "CptHangoff 1033"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides cellar deck drain caisson sump (S26)", "Macro", "DrainSump S26"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline intrusive pig signaller branch nozzle & DBB valve (1032)", "Macro", "PigSignaller 1032"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore WTIV deck turbine blade rack & modular stacking grillage (S25)", "Macro", "BladeRack S25"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea ROV dual-port hot-stab hydraulic interface manifold panel (1031)", "Macro", "HotStabPanel 1031"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore monopile internal suspended ladder track & rest flap (S24)", "Macro", "LadderRest S24"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline inline sled (ILS) & branch tee module (1030)", "Macro", "InlineSled 1030"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket grout monitoring sensor bracket & infill tubing clamp (S23)", "Macro", "GroutSensor S23"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea production manifold multipath choke valve skid (1029)", "Macro", "ChokeSkid 1029"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore wind monopile seabed scour protection collar & frond mat flange (S21)", "Macro", "ScourCollar S21"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea mudmat ballast tray & clump weight receptacle (1028)", "Macro", "BallastTray 1028"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore WTG nacelle cast steel bedplate & yaw bearing bulkhead (S19)", "Macro", "NacelleBedplate S19"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea flowline first-end pull-in head & laydown rigging sled (1027)", "Macro", "PullInHead 1027"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore jacket submerged pump caisson guide funnel & resilient centralizer (S18)", "Macro", "CaissonGuide S18"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline laydown head & 4-leg rigging bridle (1026)", "Macro", "LaydownHead 1026"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore WTG tower base segmented L-flange & pre-stressed studs (S17)", "Macro", "TowerFlange S17"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea wellhead protective debris cap & API 17H ROV receptacle (1025)", "Macro", "DebrisCap 1025"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides cantilever escape chute & muster platform (S16)", "Macro", "EscapeChute S16"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea pipeline pre-commissioning acoustic transponder skid & frame (1024)", "Macro", "TransponderSkid 1024"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore WTG monopile internal suspended transformer deck & shear mounts (S15)", "Macro", "TransformerDeck S15"])
        QTreeWidgetItem(steel_spec_cat, ["Subsea flowline ROV direct-drive rotary valve actuator receptacle (1023)", "Macro", "RovRotaryBucket 1023"])
        QTreeWidgetItem(steel_spec_cat, ["Offshore topsides cantilever workboat mooring boom & lazy-guy stanchion (S14)", "Macro", "MooringBoom S14"])

        
        # 8. Steel-Ungrouped
        steel_ung_cat = QTreeWidgetItem(self.tree, ["Steel-Ungrouped"])
        QTreeWidgetItem(steel_ung_cat, ["Full depth stiffener", "Detail", "FullStiffener"])
        
        # 9. Applications (expanded by default, matching Tekla screenshots)
        apps_cat = QTreeWidgetItem(self.tree, ["Applications"])
        apps_cat.setExpanded(True)
        QTreeWidgetItem(apps_cat, ["+ReOpen", "Application", "ReOpen"])
        QTreeWidgetItem(apps_cat, ["All views to plane", "Application", "AllViewsToPlane"])
        QTreeWidgetItem(apps_cat, ["Auto connect selected parts", "Application", "AutoConnect"])
        QTreeWidgetItem(apps_cat, ["Automatic splicing tool", "Application", "AutoSplice"])
        QTreeWidgetItem(apps_cat, ["Beam Extruder", "Application", "BeamExtruder"])
        QTreeWidgetItem(apps_cat, ["BridgeCreator", "Application", "BridgeCreator"])
        QTreeWidgetItem(apps_cat, ["Clash check - all main secondary parts bolts", "Application", "ClashCheckAll"])
        QTreeWidgetItem(apps_cat, ["Clash check - main parts only", "Application", "ClashCheckMain"])
        QTreeWidgetItem(apps_cat, ["Dynamic section cut (Shift+S)", "Application", "DynamicSectionCut"])
        QTreeWidgetItem(apps_cat, ["Walk / Fly mode (Ctrl+W)", "Application", "WalkMode"])
        QTreeWidgetItem(apps_cat, ["Model revision diff (Ctrl+Alt+V)", "Application", "RevisionDiff"])
        QTreeWidgetItem(apps_cat, ["Drawing layout & title block (Ctrl+Alt+D)", "Application", "DrawingLayout"])
        QTreeWidgetItem(apps_cat, ["Multi-view GA drawing generator (Ctrl+Alt+G)", "Application", "MultiViewDrawing"])
        
        # 10. Connections
        conn_cat = QTreeWidgetItem(self.tree, ["Connections"])
        QTreeWidgetItem(conn_cat, ["Standard connections library", "Connection", "StandardLib"])
        
        # 11. Detailing
        detail_cat = QTreeWidgetItem(self.tree, ["Detailing"])
        QTreeWidgetItem(detail_cat, ["Cope tool", "Detail", "CopeTool"])
        QTreeWidgetItem(detail_cat, ["Flange bevel", "Detail", "FlangeBevel"])
        QTreeWidgetItem(detail_cat, ["Weld preparation", "Detail", "WeldPrep"])
        
        # 12. Details
        details_cat = QTreeWidgetItem(self.tree, ["Details"])
        QTreeWidgetItem(details_cat, ["Pad footing foundation", "Detail", "PadFooting"])
        QTreeWidgetItem(details_cat, ["Strip footing beam", "Detail", "StripFooting"])
        QTreeWidgetItem(details_cat, ["Precast wall panel", "Detail", "WallPanel"])
        QTreeWidgetItem(details_cat, ["Automated rebar mesh", "Reinforcement", "RebarMesh"])
        QTreeWidgetItem(details_cat, ["Column starter bars", "Reinforcement", "StarterBars"])
        QTreeWidgetItem(details_cat, ["Lifting anchors (80)", "Detail", "LiftingAnchor80"])
        QTreeWidgetItem(details_cat, ["Anchor channel cast-in (126)", "Detail", "AnchorChannel126"])
        QTreeWidgetItem(details_cat, ["Rebar coupler (79)", "Detail", "RebarCoupler79"])
        QTreeWidgetItem(details_cat, ["Tilt-up wall bracing (1055)", "Detail", "TiltUpBracing1055"])
        
        # 13. Parts (flat label)
        parts_lbl = QTreeWidgetItem(self.tree, ["Parts"])

        # 14. Custom components
        custom_cat = QTreeWidgetItem(self.tree, ["Custom components"])
        custom_cat.setExpanded(True)
        try:
            from core.custom_components.component_engine import CustomComponentCatalogManager
            mgr = CustomComponentCatalogManager()
            for comp in mgr.list_all():
                QTreeWidgetItem(custom_cat, [comp.name, "Custom", comp.component_id])
        except Exception:
            pass

        # 14. Tekla Open API Plugins & Extensions (.NET)
        try:
            from openapi.tekla_plugin_manager import TeklaPluginManager
            p_mgr = TeklaPluginManager.instance()
            plugins = p_mgr.get_all_plugins()
            if plugins:
                plugins_cat = QTreeWidgetItem(self.tree, ["Tekla Open API Plugins (.NET)"])
                plugins_cat.setExpanded(True)
                for p in plugins:
                    p_name = p.get("name", "Plugin")
                    c_name = p.get("class_name", "")
                    QTreeWidgetItem(plugins_cat, [p_name, "OpenAPI_Plugin", c_name])
        except Exception:
            pass

    def _filter_components(self, text: str) -> None:
        query = text.lower().strip()
        for i in range(self.tree.topLevelItemCount()):
            category = self.tree.topLevelItem(i)
            cat_visible = False
            for j in range(category.childCount()):
                child = category.child(j)
                name = child.text(0).lower()
                if not query or query in name:
                    child.setHidden(False)
                    cat_visible = True
                else:
                    child.setHidden(True)
            category.setHidden(not cat_visible)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        if item.childCount() > 0:
            return
        comp_name = item.text(0)
        category_name = item.parent().text(0) if item.parent() else "General"
        is_custom = (item.text(1) == "Custom" or category_name == "Custom components")
        is_plugin = (item.text(1) == "OpenAPI_Plugin")
        comp_id = item.text(2) if is_custom else ""
        class_name = item.text(2) if is_plugin else ""
        self.component_selected.emit({
            "name": comp_name,
            "category": category_name,
            "is_custom": is_custom,
            "component_id": comp_id,
            "is_openapi_plugin": is_plugin,
            "class_name": class_name,
        })

    def set_theme_mode(self, mode: str = "dark") -> None:
        is_light = (mode == "light")
        bg_color = "#ffffff" if is_light else "#12141a"
        fg_color = "#0f172a" if is_light else "#e2e8f0"
        input_bg = "#f8fafc" if is_light else "#1e293b"
        border_color = "#cbd5e1" if is_light else "rgba(255,255,255,0.15)"
        
        self.setStyleSheet(f"""
            QDockWidget {{
                color: {fg_color};
                font-weight: bold;
                font-family: 'Segoe UI', sans-serif;
            }}
            QDockWidget::title {{
                background-color: {'#e2e8f0' if is_light else '#0e1017'};
                padding: 8px 12px;
                border-left: 3px solid {'#0284c7' if is_light else '#06b6d4'};
                color: {fg_color};
            }}
            QWidget {{
                background-color: {bg_color};
                color: {fg_color};
            }}
            QLineEdit {{
                background-color: {input_bg};
                color: {fg_color};
                border: 1px solid {border_color};
                border-radius: 4px;
                padding: 4px;
            }}
            QTreeWidget {{
                background-color: {bg_color};
                color: {fg_color};
                border: 1px solid {border_color};
                border-radius: 4px;
            }}
            QTreeWidget::item:selected {{
                background-color: {'#0284c7' if is_light else '#06b6d4'};
                color: #ffffff;
            }}
        """)
