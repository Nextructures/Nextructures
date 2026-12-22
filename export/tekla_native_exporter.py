"""
export/tekla_native_exporter.py

Zero-Plugin Tekla Structures Native Exporter (Streaming Akit C# Macro Engine).

Generates:
  1. A verified Tekla Structures 2022 C# macro (.cs) using the real entry point:
       namespace Tekla.Technology.Akit.UserScript
       {
           public class Script
           {
               public static void Run(Tekla.Technology.Akit.IScript akit)
           }
       }
  2. A companion UTF-8 TSV streaming payload (<stem>_payload.nxtv1) so models of
     any size (100,000+ objects) import cleanly with zero C# compiler limits and
     zero third-party .NET dependencies.
  3. A lossless .nxtpkg archive + TeklaStructuresModel.xml metadata when exporting
     a folder bundle (NEVER writes a fake .db1 pretending to be native Tekla DB1).

Supports Columns, Beams, PolyBeams, ContourPlates, Position/Offsets, Fittings,
CutPlanes (orthonormal basis), Welds, BoltArrays (multi-spacing), Part/Assembly
numbers, Finish, Phase, Class, and NXT_GUID round-trip user properties.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from core.nxtpkg import normalize_scene_to_nxtpkg, write_nxtpkg


def _tsv_escape(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("\\", "\\\\").replace("\t", " ").replace("\r", " ").replace("\n", " ")


def _cs_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "")


def _fmt_num(value: Any, default: float = 0.0) -> str:
    try:
        num = float(value)
        if not math.isfinite(num):
            num = default
    except (TypeError, ValueError):
        num = default
    return f"{num:.4f}".rstrip("0").rstrip(".") or "0"


def _fmt_dists(value: Any, fallback: float = 0.0) -> str:
    if isinstance(value, (list, tuple)) and value:
        parts = [_fmt_num(v) for v in value if v is not None]
        if parts:
            return ",".join(parts)
    if value is not None:
        try:
            f = float(value)
            if f != 0.0 and math.isfinite(f):
                return _fmt_num(f)
        except (TypeError, ValueError):
            pass
    return _fmt_num(fallback) if fallback > 0 else ""


class TeklaNativeExporter:
    """Exports Nextructures models into verified zero-plugin Tekla Akit C# macros."""

    @staticmethod
    def _write_streaming_payload(payload_path: Path, pkg: Dict[str, Any]) -> None:
        lines: List[str] = ["NXTV1\tUNITS=MM"]

        for p in pkg.get("parts", []):
            pid = _tsv_escape(p["id"])
            guid = _tsv_escape(p.get("guid", ""))
            ptype = _tsv_escape(p.get("type", "BEAM")).upper()
            name = _tsv_escape(p.get("name", ""))
            prof = _tsv_escape(p.get("profile", ""))
            mat = _tsv_escape(p.get("material", "S355JR"))
            cls = _tsv_escape(p.get("class", "1"))
            finish = _tsv_escape(p.get("finish", ""))
            phase = _tsv_escape(p.get("phase", 1))
            p_pfx = _tsv_escape(p.get("part_prefix", ""))
            p_no = _tsv_escape(p.get("part_start_number", 1))
            a_pfx = _tsv_escape(p.get("assembly_prefix", ""))
            a_no = _tsv_escape(p.get("assembly_start_number", 1))
            pos = p.get("position") or {}
            pos_plane = _tsv_escape(pos.get("plane", ""))
            pos_depth = _tsv_escape(pos.get("depth", ""))
            pos_rot = _tsv_escape(pos.get("rotation", ""))
            pos_poff = _fmt_num(pos.get("plane_offset", 0.0))
            pos_doff = _fmt_num(pos.get("depth_offset", 0.0))
            pos_roff = _fmt_num(pos.get("rotation_offset", 0.0))

            if ptype in ("PLATE", "CONTOUR_PLATE", "CONTOURPLATE", "BASEPLATE", "ENDPLATE", "GUSSET", "STIFFENER"):
                cpts = p.get("contour_points") or []
                if len(cpts) < 3:
                    cx, cy, cz = p.get("center", [0.0, 0.0, 0.0])
                    dx, dy, _ = p.get("dims", [300.0, 300.0, 10.0])
                    hx = max(10.0, abs(float(dx)) / 2.0)
                    hy = max(10.0, abs(float(dy)) / 2.0)
                    cpts = [
                        {"point": [cx - hx, cy - hy, cz]},
                        {"point": [cx + hx, cy - hy, cz]},
                        {"point": [cx + hx, cy + hy, cz]},
                        {"point": [cx - hx, cy + hy, cz]},
                    ]
                pts_enc = ";".join(
                    f"{_fmt_num(c['point'][0])},{_fmt_num(c['point'][1])},{_fmt_num(c['point'][2])}"
                    for c in cpts if isinstance(c, dict) and c.get("point") and len(c["point"]) == 3
                )
                lines.append("\t".join([
                    "PLATE", pid, guid, name, prof, mat, cls, finish, phase,
                    p_pfx, p_no, a_pfx, a_no, pts_enc,
                    pos_plane, pos_depth, pos_rot, pos_poff, pos_doff, pos_roff,
                ]))
            elif ptype == "POLYBEAM" and p.get("contour_points"):
                cpts = p["contour_points"]
                pts_enc = ";".join(
                    f"{_fmt_num(c['point'][0])},{_fmt_num(c['point'][1])},{_fmt_num(c['point'][2])}"
                    for c in cpts if isinstance(c, dict) and c.get("point") and len(c["point"]) == 3
                )
                lines.append("\t".join([
                    "POLYBEAM", pid, guid, name, prof, mat, cls, finish, phase,
                    p_pfx, p_no, a_pfx, a_no, pts_enc,
                    pos_plane, pos_depth, pos_rot, pos_poff, pos_doff, pos_roff,
                ]))
            else:
                sp = p.get("start_point") or [0.0, 0.0, 0.0]
                ep = p.get("end_point") or [1000.0, 0.0, 0.0]
                kind = "COLUMN" if "COLUMN" in ptype else "BEAM"
                lines.append("\t".join([
                    kind, pid, guid, name, prof, mat, cls, finish, phase,
                    p_pfx, p_no, a_pfx, a_no,
                    _fmt_num(sp[0]), _fmt_num(sp[1]), _fmt_num(sp[2]),
                    _fmt_num(ep[0]), _fmt_num(ep[1]), _fmt_num(ep[2]),
                    pos_plane, pos_depth, pos_rot, pos_poff, pos_doff, pos_roff,
                ]))

        for b in pkg.get("booleans", []):
            btype = str(b.get("type", "CUT_PLANE")).upper()
            rec_kind = "FITTING" if "FIT" in btype else "CUTPLANE"
            father = _tsv_escape(b.get("father_id", b.get("part_id", "")))
            origin = b.get("origin") or [b.get("origin_x", b.get("ox", 0.0)), b.get("origin_y", b.get("oy", 0.0)), b.get("origin_z", b.get("oz", 0.0))]
            ax = b.get("axis_x")
            ay = b.get("axis_y")
            if isinstance(ax, (list, tuple)) and len(ax) == 3 and isinstance(ay, (list, tuple)) and len(ay) == 3:
                lines.append("\t".join([
                    rec_kind, father,
                    _fmt_num(origin[0]), _fmt_num(origin[1]), _fmt_num(origin[2]),
                    "BASIS",
                    _fmt_num(ax[0]), _fmt_num(ax[1]), _fmt_num(ax[2]),
                    _fmt_num(ay[0]), _fmt_num(ay[1]), _fmt_num(ay[2]),
                ]))
            else:
                nx = b.get("normal_x", b.get("nx", 0.0))
                ny = b.get("normal_y", b.get("ny", 0.0))
                nz = b.get("normal_z", b.get("nz", 1.0))
                lines.append("\t".join([
                    rec_kind, father,
                    _fmt_num(origin[0]), _fmt_num(origin[1]), _fmt_num(origin[2]),
                    "NORMAL",
                    _fmt_num(nx), _fmt_num(ny), _fmt_num(nz),
                    "0", "0", "0",
                ]))

        for w in pkg.get("welds", []):
            main_id = _tsv_escape(w.get("main_part_id", w.get("main_id", "")))
            sec_id = _tsv_escape(w.get("secondary_part_id", w.get("secondary_id", "")))
            size_a = _fmt_num(w.get("size_above", w.get("size", 6.0)), 6.0)
            size_b = _fmt_num(w.get("size_below", 0.0), 0.0)
            type_a = _tsv_escape(w.get("type_above", w.get("weld_type", "WELD_TYPE_FILLET")))
            type_b = _tsv_escape(w.get("type_below", "WELD_TYPE_NONE"))
            shop = "1" if bool(w.get("shop_weld", w.get("is_shop_weld", True))) else "0"
            lines.append("\t".join(["WELD", main_id, sec_id, size_a, size_b, type_a, type_b, shop]))

        for blt in pkg.get("bolts", []):
            p_bolted = _tsv_escape(blt.get("part_to_be_bolted_id", blt.get("primary_id", blt.get("main_part_id", ""))))
            p_to = _tsv_escape(blt.get("part_to_bolt_to_id", blt.get("secondary_id", blt.get("secondary_part_id", ""))))
            p1 = blt.get("first_pos") or blt.get("first_position") or [0.0, 0.0, 0.0]
            p2 = blt.get("second_pos") or blt.get("second_position") or [0.0, 0.0, 100.0]
            bsize = _fmt_num(blt.get("bolt_size", blt.get("diameter", 20.0)), 20.0)
            bstd = _tsv_escape(blt.get("bolt_standard", blt.get("standard", "A325N")))
            btol = _fmt_num(blt.get("tolerance", 2.0), 2.0)
            dx_s = _fmt_dists(blt.get("dist_x_list", blt.get("dist_x")), fallback=75.0)
            dy_s = _fmt_dists(blt.get("dist_y_list", blt.get("dist_y")), fallback=0.0)
            lines.append("\t".join([
                "BOLT", p_bolted, p_to,
                _fmt_num(p1[0]), _fmt_num(p1[1]), _fmt_num(p1[2]),
                _fmt_num(p2[0]), _fmt_num(p2[1]), _fmt_num(p2[2]),
                bsize, bstd, btol, dx_s, dy_s,
            ]))

        payload_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    @staticmethod
    def _build_csharp_macro(model_name: str, payload_filename: str) -> str:
        safe_model = _cs_string(model_name)
        safe_payload = _cs_string(payload_filename)
        return f"""// ============================================================================
//  Nextructures -> Tekla Structures Zero-Plugin Streaming Import Macro
//  Model: {safe_model}
//  Payload: {safe_payload}
//  License: MIT (Open Source)
// ============================================================================
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Tekla.Structures.Geometry3d;
using Tekla.Structures.Model;
using Tekla.Technology.Akit;

namespace Tekla.Technology.Akit.UserScript
{{
    public class Script
    {{
        public static void Run(IScript akit)
        {{
            string reportPath = null;
            int created = 0;
            int skipped = 0;
            int failed = 0;
            List<string> errors = new List<string>();

            try
            {{
                Model model = new Model();
                if (!model.GetConnectionStatus())
                {{
                    errors.Add("Could not connect to an open Tekla Structures model.");
                    return;
                }}

                string modelPath = model.GetInfo().ModelPath;
                string payloadPath = LocatePayload(modelPath, "{safe_payload}");
                if (string.IsNullOrEmpty(payloadPath) || !File.Exists(payloadPath))
                {{
                    errors.Add("Payload file not found: {safe_payload}. Place it in the model folder or macros/ subfolder.");
                    WriteReport(Path.Combine(modelPath, "nextructures_import_report.txt"), created, skipped, failed, errors);
                    return;
                }}

                reportPath = payloadPath + ".import_report.txt";
                Dictionary<string, Part> partMap = new Dictionary<string, Part>();
                List<string[]> deferredBooleans = new List<string[]>();
                List<string[]> deferredWelds = new List<string[]>();
                List<string[]> deferredBolts = new List<string[]>();

                using (StreamReader reader = new StreamReader(payloadPath, Encoding.UTF8))
                {{
                    string line;
                    while ((line = reader.ReadLine()) != null)
                    {{
                        if (string.IsNullOrEmpty(line) || line.StartsWith("NXTV1"))
                        {{
                            continue;
                        }}
                        string[] f = line.Split('\\t');
                        string kind = f[0];

                        try
                        {{
                            if (kind == "BEAM" || kind == "COLUMN")
                            {{
                                if (f.Length < 19) {{ skipped++; continue; }}
                                Beam bm = kind == "COLUMN" ? new Beam(Beam.BeamTypeEnum.COLUMN) : new Beam(Beam.BeamTypeEnum.BEAM);
                                bm.Name = Unescape(f[3]);
                                bm.Profile.ProfileString = Unescape(f[4]);
                                bm.Material.MaterialString = Unescape(f[5]);
                                bm.Class = Unescape(f[6]);
                                bm.Finish = Unescape(f[7]);
                                bm.StartPoint = new Point(D(f[13]), D(f[14]), D(f[15]));
                                bm.EndPoint = new Point(D(f[16]), D(f[17]), D(f[18]));
                                ApplyNumbering(bm, f[9], f[10], f[11], f[12]);
                                if (f.Length >= 25)
                                {{
                                    ApplyPosition(bm.Position, f[19], f[20], f[21], f[22], f[23], f[24]);
                                }}
                                if (bm.Insert())
                                {{
                                    bm.SetUserProperty("NXT_GUID", Unescape(f[2]));
                                    TrySetPhase(bm, f[8]);
                                    partMap[f[1]] = bm;
                                    created++;
                                }}
                                else
                                {{
                                    failed++;
                                    errors.Add("Failed inserting " + kind + " id=" + f[1] + " profile=" + f[4]);
                                }}
                            }}
                            else if (kind == "PLATE")
                            {{
                                if (f.Length < 14) {{ skipped++; continue; }}
                                ContourPlate cp = new ContourPlate();
                                cp.Name = Unescape(f[3]);
                                cp.Profile.ProfileString = Unescape(f[4]);
                                cp.Material.MaterialString = Unescape(f[5]);
                                cp.Class = Unescape(f[6]);
                                cp.Finish = Unescape(f[7]);
                                AddContourPoints(cp.Contour, f[13]);
                                ApplyNumbering(cp, f[9], f[10], f[11], f[12]);
                                if (f.Length >= 20)
                                {{
                                    ApplyPosition(cp.Position, f[14], f[15], f[16], f[17], f[18], f[19]);
                                }}
                                if (cp.Insert())
                                {{
                                    cp.SetUserProperty("NXT_GUID", Unescape(f[2]));
                                    TrySetPhase(cp, f[8]);
                                    partMap[f[1]] = cp;
                                    created++;
                                }}
                                else
                                {{
                                    failed++;
                                    errors.Add("Failed inserting PLATE id=" + f[1] + " profile=" + f[4]);
                                }}
                            }}
                            else if (kind == "POLYBEAM")
                            {{
                                if (f.Length < 14) {{ skipped++; continue; }}
                                PolyBeam pb = new PolyBeam();
                                pb.Name = Unescape(f[3]);
                                pb.Profile.ProfileString = Unescape(f[4]);
                                pb.Material.MaterialString = Unescape(f[5]);
                                pb.Class = Unescape(f[6]);
                                pb.Finish = Unescape(f[7]);
                                AddContourPoints(pb.Contour, f[13]);
                                ApplyNumbering(pb, f[9], f[10], f[11], f[12]);
                                if (f.Length >= 20)
                                {{
                                    ApplyPosition(pb.Position, f[14], f[15], f[16], f[17], f[18], f[19]);
                                }}
                                if (pb.Insert())
                                {{
                                    pb.SetUserProperty("NXT_GUID", Unescape(f[2]));
                                    TrySetPhase(pb, f[8]);
                                    partMap[f[1]] = pb;
                                    created++;
                                }}
                                else
                                {{
                                    failed++;
                                    errors.Add("Failed inserting POLYBEAM id=" + f[1] + " profile=" + f[4]);
                                }}
                            }}
                            else if (kind == "FITTING" || kind == "CUTPLANE")
                            {{
                                deferredBooleans.Add(f);
                            }}
                            else if (kind == "WELD")
                            {{
                                deferredWelds.Add(f);
                            }}
                            else if (kind == "BOLT")
                            {{
                                deferredBolts.Add(f);
                            }}
                        }}
                        catch (Exception ex)
                        {{
                            failed++;
                            errors.Add("Error on record " + kind + ": " + ex.Message);
                        }}
                    }}
                }}

                // Pass 2: Fittings & CutPlanes with strict father lookup and orthonormal basis
                foreach (string[] f in deferredBooleans)
                {{
                    if (f.Length < 12) {{ skipped++; continue; }}
                    Part father;
                    if (!partMap.TryGetValue(f[1], out father))
                    {{
                        skipped++;
                        errors.Add(f[0] + " skipped: missing father part id=" + f[1]);
                        continue;
                    }}
                    Plane plane = new Plane();
                    plane.Origin = new Point(D(f[2]), D(f[3]), D(f[4]));
                    if (f[5] == "BASIS")
                    {{
                        plane.AxisX = new Vector(D(f[6]), D(f[7]), D(f[8]));
                        plane.AxisY = new Vector(D(f[9]), D(f[10]), D(f[11]));
                    }}
                    else
                    {{
                        Vector ax, ay;
                        BuildOrthonormalBasis(new Vector(D(f[6]), D(f[7]), D(f[8])), out ax, out ay);
                        plane.AxisX = ax;
                        plane.AxisY = ay;
                    }}

                    bool ok;
                    if (f[0] == "FITTING")
                    {{
                        Fitting fit = new Fitting();
                        fit.Father = father;
                        fit.Plane = plane;
                        ok = fit.Insert();
                    }}
                    else
                    {{
                        CutPlane cut = new CutPlane();
                        cut.Father = father;
                        cut.Plane = plane;
                        ok = cut.Insert();
                    }}
                    if (ok) created++; else failed++;
                }}

                // Pass 3: Welds (strict parent lookup — NEVER falls back to arbitrary members)
                foreach (string[] f in deferredWelds)
                {{
                    if (f.Length < 8) {{ skipped++; continue; }}
                    Part mainPart, secPart;
                    if (!partMap.TryGetValue(f[1], out mainPart) || !partMap.TryGetValue(f[2], out secPart))
                    {{
                        skipped++;
                        errors.Add("WELD skipped: missing main=" + f[1] + " or secondary=" + f[2]);
                        continue;
                    }}
                    Weld w = new Weld();
                    w.MainObject = mainPart;
                    w.SecondaryObject = secPart;
                    w.SizeAbove = D(f[3]);
                    w.SizeBelow = D(f[4]);
                    w.TypeAbove = ParseWeldType(f[5], BaseWeld.WeldTypeEnum.WELD_TYPE_FILLET);
                    w.TypeBelow = ParseWeldType(f[6], BaseWeld.WeldTypeEnum.WELD_TYPE_NONE);
                    w.ShopWeld = (f[7] == "1");
                    if (w.Insert()) created++; else failed++;
                }}

                // Pass 4: BoltArrays (strict parent lookup + full spacing lists)
                foreach (string[] f in deferredBolts)
                {{
                    if (f.Length < 14) {{ skipped++; continue; }}
                    Part bolted, boltTo;
                    if (!partMap.TryGetValue(f[1], out bolted) || !partMap.TryGetValue(f[2], out boltTo))
                    {{
                        skipped++;
                        errors.Add("BOLT skipped: missing primary=" + f[1] + " or secondary=" + f[2]);
                        continue;
                    }}
                    BoltArray ba = new BoltArray();
                    ba.PartToBeBolted = bolted;
                    ba.PartToBoltTo = boltTo;
                    ba.FirstPosition = new Point(D(f[3]), D(f[4]), D(f[5]));
                    ba.SecondPosition = new Point(D(f[6]), D(f[7]), D(f[8]));
                    ba.BoltSize = D(f[9]) > 0 ? D(f[9]) : 20.0;
                    ba.BoltStandard = string.IsNullOrEmpty(f[10]) ? "A325N" : Unescape(f[10]);
                    ba.Tolerance = D(f[11]) >= 0 ? D(f[11]) : 2.0;
                    ba.Bolt = true;
                    AddDistList(ba, true, f[12]);
                    AddDistList(ba, false, f[13]);
                    if (ba.Insert()) created++; else failed++;
                }}

                model.CommitChanges("Nextructures Import: {safe_model}");
            }}
            catch (Exception ex)
            {{
                failed++;
                errors.Add("Fatal macro error: " + ex.Message);
            }}
            finally
            {{
                if (!string.IsNullOrEmpty(reportPath))
                {{
                    WriteReport(reportPath, created, skipped, failed, errors);
                }}
            }}
        }}

        private static string LocatePayload(string modelPath, string fileName)
        {{
            string[] candidates = new string[]
            {{
                Path.Combine(modelPath, fileName),
                Path.Combine(modelPath, "macros", fileName),
                Path.Combine(Environment.CurrentDirectory, fileName)
            }};
            foreach (string c in candidates)
            {{
                if (File.Exists(c)) return c;
            }}
            return candidates[0];
        }}

        private static void BuildOrthonormalBasis(Vector normal, out Vector axisX, out Vector axisY)
        {{
            double len = normal.GetLength();
            if (len < 1e-9)
            {{
                axisX = new Vector(1, 0, 0);
                axisY = new Vector(0, 1, 0);
                return;
            }}
            Vector n = new Vector(normal.X / len, normal.Y / len, normal.Z / len);
            Vector refVec = Math.Abs(n.Z) < 0.9 ? new Vector(0, 0, 1) : new Vector(1, 0, 0);
            axisX = refVec.Cross(n);
            axisX.Normalize();
            axisY = n.Cross(axisX);
            axisY.Normalize();
        }}

        private static void AddContourPoints(Contour contour, string encoded)
        {{
            if (string.IsNullOrEmpty(encoded)) return;
            foreach (string token in encoded.Split(';'))
            {{
                string[] c = token.Split(',');
                if (c.Length >= 3)
                {{
                    contour.AddContourPoint(new ContourPoint(new Point(D(c[0]), D(c[1]), D(c[2])), null));
                }}
            }}
        }}

        private static void AddDistList(BoltArray ba, bool isX, string encoded)
        {{
            if (string.IsNullOrEmpty(encoded)) return;
            foreach (string tok in encoded.Split(','))
            {{
                double val = D(tok);
                if (isX) ba.AddBoltDistX(val);
                else ba.AddBoltDistY(val);
            }}
        }}

        private static void ApplyNumbering(Part part, string pPfx, string pNo, string aPfx, string aNo)
        {{
            if (!string.IsNullOrEmpty(pPfx)) part.PartNumber.Prefix = Unescape(pPfx);
            int pStart;
            if (int.TryParse(pNo, NumberStyles.Integer, CultureInfo.InvariantCulture, out pStart) && pStart > 0)
                part.PartNumber.StartNumber = pStart;
            if (!string.IsNullOrEmpty(aPfx)) part.AssemblyNumber.Prefix = Unescape(aPfx);
            int aStart;
            if (int.TryParse(aNo, NumberStyles.Integer, CultureInfo.InvariantCulture, out aStart) && aStart > 0)
                part.AssemblyNumber.StartNumber = aStart;
        }}

        private static void ApplyPosition(Position pos, string planeStr, string depthStr, string rotStr, string pOff, string dOff, string rOff)
        {{
            if (!string.IsNullOrEmpty(planeStr))
            {{
                Position.PlaneEnum pe;
                if (Enum.TryParse<Position.PlaneEnum>(planeStr, true, out pe)) pos.Plane = pe;
            }}
            if (!string.IsNullOrEmpty(depthStr))
            {{
                Position.DepthEnum de;
                if (Enum.TryParse<Position.DepthEnum>(depthStr, true, out de)) pos.Depth = de;
            }}
            if (!string.IsNullOrEmpty(rotStr))
            {{
                Position.RotationEnum re;
                if (Enum.TryParse<Position.RotationEnum>(rotStr, true, out re)) pos.Rotation = re;
            }}
            pos.PlaneOffset = D(pOff);
            pos.DepthOffset = D(dOff);
            pos.RotationOffset = D(rOff);
        }}

        private static BaseWeld.WeldTypeEnum ParseWeldType(string name, BaseWeld.WeldTypeEnum fallback)
        {{
            if (string.IsNullOrEmpty(name)) return fallback;
            BaseWeld.WeldTypeEnum val;
            if (Enum.TryParse<BaseWeld.WeldTypeEnum>(name, true, out val)) return val;
            return fallback;
        }}

        private static void TrySetPhase(Part part, string phaseStr)
        {{
            int num;
            if (int.TryParse(phaseStr, NumberStyles.Integer, CultureInfo.InvariantCulture, out num) && num > 0)
            {{
                part.SetPhase(new Phase(num));
            }}
        }}

        private static double D(string s)
        {{
            double v;
            if (double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out v)) return v;
            return 0.0;
        }}

        private static string Unescape(string s)
        {{
            return string.IsNullOrEmpty(s) ? "" : s.Replace("\\\\\\\\", "\\\\");
        }}

        private static void WriteReport(string path, int created, int skipped, int failed, List<string> errors)
        {{
            try
            {{
                StringBuilder sb = new StringBuilder();
                sb.AppendLine("Nextructures -> Tekla Import Report");
                sb.AppendLine("Created: " + created);
                sb.AppendLine("Skipped: " + skipped);
                sb.AppendLine("Failed:  " + failed);
                if (errors.Count > 0)
                {{
                    sb.AppendLine("--- Errors / Warnings ---");
                    foreach (string e in errors) sb.AppendLine(e);
                }}
                File.WriteAllText(path, sb.ToString(), Encoding.UTF8);
            }}
            catch {{ }}
        }}
    }}
}}
"""

    def export_to_csharp_script(
        self,
        scene_objects: Union[List[Dict[str, Any]], Dict[str, Any]],
        output_cs_file: str,
        model_name: str = "Nextructures_Model",
        welds: Optional[List[Dict[str, Any]]] = None,
        bolts: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """
        Generates a verified Tekla Structures 2022 Akit C# macro (.cs) alongside
        a companion streaming payload (<stem>_payload.nxtv1) in the same folder.
        """
        out_p = Path(output_cs_file)
        out_p.parent.mkdir(parents=True, exist_ok=True)

        if isinstance(scene_objects, dict):
            extra_welds = scene_objects.get("welds", [])
            extra_bolts = scene_objects.get("bolts", [])
            extra_booleans = scene_objects.get("booleans", [])
            raw_objs = scene_objects.get("objects", scene_objects.get("elements", scene_objects.get("parts", [])))
        else:
            extra_welds = []
            extra_bolts = []
            extra_booleans = []
            raw_objs = scene_objects

        pkg = normalize_scene_to_nxtpkg(
            raw_objs,
            model_name=model_name,
            welds=list(welds or extra_welds),
            bolts=list(bolts or extra_bolts),
            booleans=extra_booleans,
        )

        payload_path = out_p.with_name(f"{out_p.stem}_payload.nxtv1")
        self._write_streaming_payload(payload_path, pkg)

        cs_code = self._build_csharp_macro(model_name, payload_path.name)
        out_p.write_text(cs_code, encoding="utf-8")
        return str(out_p.resolve())

    def export_to_tekla_folder(
        self,
        scene_objects: List[Dict[str, Any]],
        target_folder: str,
        model_name: str = "Nextructures_Model",
    ) -> str:
        """
        Exports a clean Tekla transfer folder (NO fake native .db1):
          - TeklaStructuresModel.xml (reference metadata)
          - <model_name>.nxtpkg (lossless open package v1.0)
          - macros/Nextructures_ImportMacro.cs (verified Akit macro)
          - macros/Nextructures_ImportMacro_payload.nxtv1 (streaming payload)
        """
        folder_p = Path(target_folder)
        folder_p.mkdir(parents=True, exist_ok=True)
        (folder_p / "attributes").mkdir(exist_ok=True)
        (folder_p / "drawings").mkdir(exist_ok=True)
        macros_dir = folder_p / "macros"
        macros_dir.mkdir(exist_ok=True)

        xml_content = f"""<?xml version="1.0" encoding="utf-8"?>
<TeklaStructuresModels>
  <Model>
    <Name>{model_name}</Name>
    <Designer>Nextructures OpenBIM</Designer>
    <Description>Zero-Plugin Tekla Transfer Bundle (run macros/Nextructures_ImportMacro.cs inside Tekla)</Description>
    <Version>2022.0</Version>
    <Environment>Default</Environment>
  </Model>
</TeklaStructuresModels>
"""
        (folder_p / "TeklaStructuresModel.xml").write_text(xml_content, encoding="utf-8")
        write_nxtpkg(folder_p / f"{model_name}.nxtpkg", scene_objects, model_name=model_name)

        macro_path = macros_dir / "Nextructures_ImportMacro.cs"
        self.export_to_csharp_script(scene_objects, str(macro_path), model_name=model_name)
        return str(folder_p.resolve())
