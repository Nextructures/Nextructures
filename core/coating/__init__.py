"""
core.coating package

Surface Treatment, Protective Coatings & Passive Fire Protection (PFP) Systems.
Provides commercial parity with Tekla Structures 2024/2025:
- ISO 12944 paint systems & ISO 8501-1 / SSPC blast cleaning standards
- Passive Fire Protection (PFP) section factor (Ap/V) and thickness engineering
- 3D fireproofing jackets, block-out clear zones, and material takeoff schedules
"""

from .coating_engine import (
    CorrosivityCategory,
    SurfacePrepGrade,
    SspcStandard,
    PfpType,
    ExposureType,
    PaintCoat,
    CoatingSystemSpec,
    SectionFactorResult,
    SectionFactorCalculator,
    PfpCalculationResult,
    CoatingCalculationResult,
    CoatingEngine
)

from .fireproofing_engine import (
    FireproofingJacketType,
    BlockoutInterval,
    FireproofingJacket,
    FireproofingScheduleManager
)

__all__ = [
    # Coating & Surface Prep
    "CorrosivityCategory",
    "SurfacePrepGrade",
    "SspcStandard",
    "PfpType",
    "ExposureType",
    "PaintCoat",
    "CoatingSystemSpec",
    "SectionFactorResult",
    "SectionFactorCalculator",
    "PfpCalculationResult",
    "CoatingCalculationResult",
    "CoatingEngine",

    # Fireproofing Jackets & Schedules
    "FireproofingJacketType",
    "BlockoutInterval",
    "FireproofingJacket",
    "FireproofingScheduleManager",
]
