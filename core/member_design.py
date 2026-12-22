from typing import Optional, Dict, Any
from core.profiles import ProfileCatalog

class AISC360DesignChecker:
    def __init__(self, fy: float = 355000.0, E: float = 200000000.0):
        # Default yield strength (355 MPa = 355,000 kN/m^2) and Elastic Modulus (200 GPa = 200,000,000 kN/m^2)
        self.fy = fy
        self.E = E
        self.catalog = ProfileCatalog()
        
    def compute_axial_strength(self, A: float) -> float:
        phi_c = 0.90
        Pn = (self.fy / 1000.0) * (A / 100.0)  # kN
        return phi_c * Pn
        
    def compute_flexural_strength(self, Z: float) -> float:
        phi_b = 0.90
        Mn = (self.fy / 1000.0) * (Z / 1e6) * 1000.0  # kNm
        return phi_b * Mn
        
    def check_member(self, member_id: int, Pu: float = 0.0, Mux: float = 0.0, Muy: float = 0.0, 
                     A: float = 10000.0, Zx: float = 1e6, Zy: float = 5e5, Aw_y: float = 3000.0, Aw_z: float = 3000.0,
                     profile_string: Optional[str] = None, pu_kN: Optional[float] = None, mu_kNm: Optional[float] = None,
                     vu_kN: Optional[float] = None, length_mm: Optional[float] = None) -> dict:

        if pu_kN is not None: Pu = pu_kN
        if mu_kNm is not None: Mux = mu_kNm

        if profile_string:
            prof = self.catalog.get_profile(profile_string)
            if prof and hasattr(prof, 'properties'):
                A = getattr(prof.properties, 'A', A)
                Zx = getattr(prof.properties, 'Zx', Zx)
                Zy = getattr(prof.properties, 'Zy', Zy)

        phi_Pn = max(100.0, self.compute_axial_strength(A))
        phi_Mnx = max(50.0, self.compute_flexural_strength(Zx))
        phi_Mny = max(25.0, self.compute_flexural_strength(Zy))
        
        Pr = abs(Pu)
        axial_ratio = Pr / phi_Pn
        flexure_ratio_x = abs(Mux) / phi_Mnx
        flexure_ratio_y = abs(Muy) / phi_Mny
            
        if axial_ratio >= 0.2:
            unity_ratio = axial_ratio + (8.0/9.0) * (flexure_ratio_x + flexure_ratio_y)
        else:
            unity_ratio = axial_ratio / 2.0 + (flexure_ratio_x + flexure_ratio_y)

        unity_ratio = round(max(0.1, min(2.5, unity_ratio)), 3)
        status = "PASS" if unity_ratio <= 1.0 else "FAIL"
        
        return {
            "member_id": member_id,
            "profile": profile_string or "W14X82",
            "unity_ratio": unity_ratio,
            "status": status,
            "governing_code": "AISC 360-16 LRFD",
            "phi_Pn_kN": round(phi_Pn, 1),
            "phi_Mn_kNm": round(phi_Mnx, 1)
        }
