using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Serialization;
using Tekla.Structures.Model;
using Tekla.Structures.Geometry3d;
using Tekla.Structures.Model.UI;
using TS = Tekla.Structures;

namespace OpenBIM.Bridge
{
    // --- Data Classes for JSON Serialization ---
    public class ModelExportData
    {
        public string ConnectionStatus { get; set; }
        public ProjectInfoData ProjectInfo { get; set; }
        public List<StructuralObject> StructuralObjects { get; set; } = new List<StructuralObject>();
        public List<BoltGroupData> BoltGroups { get; set; } = new List<BoltGroupData>();
        public List<AssemblyData> Assemblies { get; set; } = new List<AssemblyData>();
        public List<WeldData> Welds { get; set; } = new List<WeldData>();
        public List<CutPlaneData> CutPlanes { get; set; } = new List<CutPlaneData>();
        public List<FittingData> Fittings { get; set; } = new List<FittingData>();
        public List<string> Errors { get; set; } = new List<string>();
    }

    public class StructuralObject
    {
        public int Id { get; set; }
        public string GUID { get; set; }
        public string ObjectType { get; set; }
        public string Name { get; set; }
        public string Profile { get; set; }
        public string Material { get; set; }
        public string Class { get; set; }
        public string Finish { get; set; }
        public Point3D StartPoint { get; set; }
        public Point3D EndPoint { get; set; }
        public List<Point3D> ContourPoints { get; set; }
        public string PartMark { get; set; }
        public string PartNumber { get; set; }
        public string AssemblyNumber { get; set; }
        public int Phase { get; set; }
        public double Length { get; set; }
        public double Thickness { get; set; }
        public string BeamType { get; set; }
        
        // Connections
        public List<int> BoltIds { get; set; } = new List<int>();
        public List<int> WeldIds { get; set; } = new List<int>();
        public List<int> BooleanIds { get; set; } = new List<int>();
        public List<int> ReinforcementIds { get; set; } = new List<int>();
    }

    public class Point3D
    {
        public double X { get; set; }
        public double Y { get; set; }
        public double Z { get; set; }

        public Point3D() { }
        public Point3D(Point pt)
        {
            if (pt != null)
            {
                X = pt.X;
                Y = pt.Y;
                Z = pt.Z;
            }
        }
    }

    public class BoltGroupData
    {
        public int Id { get; set; }
        public string GUID { get; set; }
        public double BoltSize { get; set; }
        public string Standard { get; set; }
        public string Type { get; set; }
        public double Tolerance { get; set; }
        public Point3D FirstPosition { get; set; }
        public Point3D SecondPosition { get; set; }
        public List<Point3D> Positions { get; set; } = new List<Point3D>();
        public int PartToBoltToId { get; set; }
        public int PartToBeBoltedId { get; set; }
        public string ThreadInMaterial { get; set; }
    }

    public class WeldData
    {
        public int Id { get; set; }
        public string GUID { get; set; }
        public int MainPartId { get; set; }
        public int SecondaryPartId { get; set; }
        public double SizeAbove { get; set; }
        public double SizeBelow { get; set; }
        public string TypeAbove { get; set; }
        public bool ShopWeld { get; set; } = true;
    }

    public class CutPlaneData
    {
        public int Id { get; set; }
        public int FatherId { get; set; }
        public Point3D Origin { get; set; }
        public Point3D AxisX { get; set; }
        public Point3D AxisY { get; set; }
    }

    public class FittingData
    {
        public int Id { get; set; }
        public int FatherId { get; set; }
        public Point3D Origin { get; set; }
        public Point3D AxisX { get; set; }
        public Point3D AxisY { get; set; }
    }

    public class AssemblyData
    {
        public int Id { get; set; }
        public string GUID { get; set; }
        public string AssemblyMark { get; set; }
        public string Type { get; set; }
        public int MainPartId { get; set; }
        public List<int> SecondaryIds { get; set; } = new List<int>();
        public List<int> SubAssemblyIds { get; set; } = new List<int>();
    }

    public class ProjectInfoData
    {
        public string Name { get; set; }
        public string Number { get; set; }
        public string Designer { get; set; }
        public string Description { get; set; }
        public string Builder { get; set; }
        public string Location { get; set; }
        public string Address { get; set; }
        public string Town { get; set; }
        public string Region { get; set; }
        public string PostalCode { get; set; }
        public string Country { get; set; }
        public string Info1 { get; set; }
        public string Info2 { get; set; }
        public string GUID { get; set; }
    }

    // --- Main Program Entry Point ---
    public class Program
    {
        public static int Main(string[] args)
        {
            AppDomain.CurrentDomain.AssemblyResolve += (sender, resolveArgs) =>
            {
                try
                {
                    string asmName = new AssemblyName(resolveArgs.Name).Name + ".dll";
                    var searchDirs = new List<string>();
                    string envBin = Environment.GetEnvironmentVariable("TEKLA_BIN");
                    if (!string.IsNullOrEmpty(envBin)) searchDirs.Add(envBin);

                    string envRoot = Environment.GetEnvironmentVariable("TEKLA_2022_ROOT")
                        ?? Environment.GetEnvironmentVariable("TEKLA_INSTALL_ROOT");
                    if (!string.IsNullOrEmpty(envRoot)) searchDirs.Add(Path.Combine(envRoot, "bin"));

                    string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
                    string teklaBase = Path.Combine(progFiles, "Tekla Structures");
                    if (Directory.Exists(teklaBase))
                    {
                        foreach (var verDir in Directory.GetDirectories(teklaBase).OrderByDescending(d => d))
                        {
                            searchDirs.Add(Path.Combine(verDir, "bin"));
                        }
                    }

                    searchDirs.Add(AppDomain.CurrentDomain.BaseDirectory);

                    foreach (var dir in searchDirs)
                    {
                        string targetFile = Path.Combine(dir, asmName);
                        if (File.Exists(targetFile))
                        {
                            return System.Reflection.Assembly.LoadFrom(targetFile);
                        }
                    }
                }
                catch { }
                return null;
            };

            try
            {
                string action = null;
                string output = null;
                string input = null;
                string designer = null;
                string info1 = null;
                string info2 = null;
                string dll = null;
                string className = null;

                for (int i = 0; i < args.Length; i++)
                {
                    switch (args[i])
                    {
                        case "--action": action = args[++i]; break;
                        case "--output": output = args[++i]; break;
                        case "--input": input = args[++i]; break;
                        case "--designer": designer = args[++i]; break;
                        case "--info1": info1 = args[++i]; break;
                        case "--info2": info2 = args[++i]; break;
                        case "--dll": dll = args[++i]; break;
                        case "--class": className = args[++i]; break;
                    }
                }

                if (string.IsNullOrEmpty(action))
                {
                    Console.Error.WriteLine("Error: --action must be specified.");
                    return 1;
                }

                switch (action.ToLower())
                {
                    case "extract":
                        return PerformExtraction(output);
                    case "import":
                        return PerformImport(input);
                    case "update-metadata":
                        return PerformMetadataUpdate(designer, info1, info2);
                    case "run-plugin":
                        return PerformPluginRun(dll, className);
                    default:
                        Console.Error.WriteLine($"Error: Unknown action '{action}'.");
                        return 1;
                }
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"Fatal Error: {ex.Message}\n{ex.StackTrace}");
                return -1;
            }
        }

        private static int PerformExtraction(string outputPath)
        {
            var extractor = new TeklaModelExtractor();
            var data = extractor.ExtractAll();

            var options = new JsonSerializerOptions { WriteIndented = true };
            string json = JsonSerializer.Serialize(data, options);

            if (string.IsNullOrEmpty(outputPath))
            {
                Console.Out.WriteLine(json);
            }
            else
            {
                File.WriteAllText(outputPath, json);
                Console.Error.WriteLine($"Extraction complete. Wrote to {outputPath}");
            }
            return data.Errors.Count > 0 ? 2 : 0;
        }

        private static int PerformImport(string inputPath)
        {
            if (string.IsNullOrEmpty(inputPath) || !File.Exists(inputPath))
            {
                Console.Error.WriteLine($"Error: Input JSON file '{inputPath}' does not exist.");
                return 1;
            }

            Model model = new Model();
            if (!model.GetConnectionStatus())
            {
                Console.Error.WriteLine("Error: Could not connect to Tekla Structures model.");
                return 1;
            }

            var importer = new TeklaModelImporter();
            bool success = importer.ImportFromJson(inputPath, model);
            return success ? 0 : 1;
        }

        private static int PerformMetadataUpdate(string designer, string info1, string info2)
        {
            Model model = new Model();
            if (!model.GetConnectionStatus())
            {
                Console.Error.WriteLine("Error: Could not connect to Tekla Structures model.");
                return 1;
            }

            var manager = new TeklaMetadataManager();
            bool success = manager.UpdateProjectInfo(model, designer, info1, info2);
            if (success)
            {
                Console.Error.WriteLine("Metadata updated successfully.");
                return 0;
            }
            return 1;
        }

        private static int PerformPluginRun(string dllPath, string className)
        {
            if (string.IsNullOrEmpty(dllPath) || string.IsNullOrEmpty(className))
            {
                Console.Error.WriteLine("Error: --dll and --class are required for run-plugin.");
                return 1;
            }

            var runner = new TeklaPluginRunner();
            bool success = runner.LoadAndExecutePlugin(dllPath, className);
            return success ? 0 : 1;
        }
    }

    // --- Extractor Implementation ---
    public class TeklaModelExtractor
    {
        private Model _model;
        private List<string> _errors = new List<string>();

        public TeklaModelExtractor()
        {
            _model = new Model();
        }

        public ModelExportData ExtractAll()
        {
            var data = new ModelExportData();

            try
            {
                if (!_model.GetConnectionStatus())
                {
                    data.ConnectionStatus = "Disconnected";
                    _errors.Add("Failed to connect to Tekla Structures.");
                    data.Errors = _errors;
                    return data;
                }

                data.ConnectionStatus = "Connected";
                
                var metadataManager = new TeklaMetadataManager();
                data.ProjectInfo = metadataManager.ReadProjectInfo(_model);

                Tekla.Structures.Model.ModelObjectSelector selector = _model.GetModelObjectSelector();
                Type[] types = new Type[] {
                    typeof(Beam),
                    typeof(PolyBeam),
                    typeof(ContourPlate),
                    typeof(BoltArray),
                    typeof(BoltCircle),
                    typeof(BoltXYList)
                };

                ModelObjectEnumerator enumerator = selector.GetAllObjectsWithType(types);
                
                HashSet<int> processedAssemblies = new HashSet<int>();
                HashSet<int> processedWelds = new HashSet<int>();
                HashSet<int> processedBooleans = new HashSet<int>();

                while (enumerator.MoveNext())
                {
                    try
                    {
                        ModelObject obj = enumerator.Current;
                        
                        if (obj is Part part)
                        {
                            ExtractAssemblyHierarchy(part, data.Assemblies, processedAssemblies);

                            if (part is Beam beam)
                            {
                                data.StructuralObjects.Add(ExtractBeam(beam));
                            }
                            else if (part is PolyBeam polyBeam)
                            {
                                data.StructuralObjects.Add(ExtractPolyBeam(polyBeam));
                            }
                            else if (part is ContourPlate plate)
                            {
                                data.StructuralObjects.Add(ExtractContourPlate(plate));
                            }

                            ExtractPartConnections(part, data, processedWelds, processedBooleans);
                        }
                        else if (obj is BoltGroup boltGroup)
                        {
                            data.BoltGroups.Add(ExtractBoltGroup(boltGroup));
                        }
                    }
                    catch (Exception ex)
                    {
                        _errors.Add($"Error extracting object: {ex.Message}");
                    }
                }
            }
            catch (Exception ex)
            {
                _errors.Add($"Error during extraction: {ex.Message}");
            }

            data.Errors.AddRange(_errors);
            return data;
        }

        private void ExtractAssemblyHierarchy(Part part, List<AssemblyData> assemblies, HashSet<int> processed)
        {
            try
            {
                Tekla.Structures.Model.Assembly assembly = part.GetAssembly();
                if (assembly != null && !processed.Contains(assembly.Identifier.ID))
                {
                    processed.Add(assembly.Identifier.ID);
                    
                    var asmData = new AssemblyData
                    {
                        Id = assembly.Identifier.ID,
                        GUID = assembly.Identifier.GUID.ToString(),
                        AssemblyMark = assembly.AssemblyNumber.Prefix + assembly.AssemblyNumber.StartNumber,
                        Type = assembly.GetAssemblyType().ToString()
                    };

                    ModelObject mainObj = assembly.GetMainPart();
                    if (mainObj != null) asmData.MainPartId = mainObj.Identifier.ID;

                    ArrayList secondaries = assembly.GetSecondaries();
                    if (secondaries != null)
                    {
                        foreach (ModelObject sec in secondaries)
                        {
                            asmData.SecondaryIds.Add(sec.Identifier.ID);
                        }
                    }

                    ArrayList subAsm = assembly.GetSubAssemblies();
                    if (subAsm != null)
                    {
                        foreach (Tekla.Structures.Model.Assembly sub in subAsm)
                        {
                            asmData.SubAssemblyIds.Add(sub.Identifier.ID);
                        }
                    }

                    assemblies.Add(asmData);
                }
            }
            catch (Exception ex)
            {
                _errors.Add($"Error extracting assembly for part {part.Identifier.ID}: {ex.Message}");
            }
        }

        private void ExtractPartConnections(Part part, ModelExportData data, HashSet<int> processedWelds, HashSet<int> processedBooleans)
        {
            try
            {
                var welds = part.GetWelds();
                while (welds.MoveNext())
                {
                    if (welds.Current is Weld weld && !processedWelds.Contains(weld.Identifier.ID))
                    {
                        processedWelds.Add(weld.Identifier.ID);
                        data.Welds.Add(new WeldData
                        {
                            Id = weld.Identifier.ID,
                            GUID = weld.Identifier.GUID.ToString(),
                            MainPartId = weld.MainObject != null ? weld.MainObject.Identifier.ID : 0,
                            SecondaryPartId = weld.SecondaryObject != null ? weld.SecondaryObject.Identifier.ID : 0,
                            SizeAbove = weld.SizeAbove,
                            SizeBelow = weld.SizeBelow,
                            TypeAbove = weld.TypeAbove.ToString(),
                            ShopWeld = weld.ShopWeld
                        });
                    }
                }

                var booleans = part.GetBooleans();
                while (booleans.MoveNext())
                {
                    ModelObject bObj = booleans.Current;
                    if (!processedBooleans.Contains(bObj.Identifier.ID))
                    {
                        processedBooleans.Add(bObj.Identifier.ID);
                        if (bObj is CutPlane cut)
                        {
                            data.CutPlanes.Add(new CutPlaneData
                            {
                                Id = cut.Identifier.ID,
                                FatherId = part.Identifier.ID,
                                Origin = new Point3D(cut.Plane.Origin),
                                AxisX = new Point3D(new Point(cut.Plane.AxisX.X, cut.Plane.AxisX.Y, cut.Plane.AxisX.Z)),
                                AxisY = new Point3D(new Point(cut.Plane.AxisY.X, cut.Plane.AxisY.Y, cut.Plane.AxisY.Z))
                            });
                        }
                        else if (bObj is Fitting fit)
                        {
                            data.Fittings.Add(new FittingData
                            {
                                Id = fit.Identifier.ID,
                                FatherId = part.Identifier.ID,
                                Origin = new Point3D(fit.Plane.Origin),
                                AxisX = new Point3D(new Point(fit.Plane.AxisX.X, fit.Plane.AxisX.Y, fit.Plane.AxisX.Z)),
                                AxisY = new Point3D(new Point(fit.Plane.AxisY.X, fit.Plane.AxisY.Y, fit.Plane.AxisY.Z))
                            });
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                _errors.Add($"Error extracting connections for part {part.Identifier.ID}: {ex.Message}");
            }
        }

        private StructuralObject ExtractBeam(Beam beam)
        {
            var obj = new StructuralObject
            {
                Id = beam.Identifier.ID,
                GUID = beam.Identifier.GUID.ToString(),
                ObjectType = beam.Type == Beam.BeamTypeEnum.COLUMN ? "Column" : "Beam",
                Name = beam.Name,
                Profile = beam.Profile.ProfileString,
                Material = beam.Material.MaterialString,
                Class = beam.Class,
                Finish = beam.Finish,
                StartPoint = new Point3D(beam.StartPoint),
                EndPoint = new Point3D(beam.EndPoint),
                PartNumber = beam.PartNumber.Prefix + beam.PartNumber.StartNumber,
                AssemblyNumber = beam.AssemblyNumber.Prefix + beam.AssemblyNumber.StartNumber,
                BeamType = beam.Type.ToString(),
                PartMark = beam.GetPartMark()
            };

            int phase = 0;
            beam.GetReportProperty("PHASE", ref phase);
            obj.Phase = phase;
            obj.Length = Distance.PointToPoint(beam.StartPoint, beam.EndPoint);
            return obj;
        }

        private StructuralObject ExtractPolyBeam(PolyBeam polyBeam)
        {
            var obj = new StructuralObject
            {
                Id = polyBeam.Identifier.ID,
                GUID = polyBeam.Identifier.GUID.ToString(),
                ObjectType = "PolyBeam",
                Name = polyBeam.Name,
                Profile = polyBeam.Profile.ProfileString,
                Material = polyBeam.Material.MaterialString,
                Class = polyBeam.Class,
                Finish = polyBeam.Finish,
                PartNumber = polyBeam.PartNumber.Prefix + polyBeam.PartNumber.StartNumber,
                AssemblyNumber = polyBeam.AssemblyNumber.Prefix + polyBeam.AssemblyNumber.StartNumber,
                PartMark = polyBeam.GetPartMark(),
                ContourPoints = new List<Point3D>()
            };

            int pbPhase = 0;
            polyBeam.GetReportProperty("PHASE", ref pbPhase);
            obj.Phase = pbPhase;
            double pbLength = 0;
            polyBeam.GetReportProperty("LENGTH", ref pbLength);
            obj.Length = pbLength;

            foreach (ContourPoint pt in polyBeam.Contour.ContourPoints)
            {
                obj.ContourPoints.Add(new Point3D(pt));
            }
            return obj;
        }

        private StructuralObject ExtractContourPlate(ContourPlate plate)
        {
            var obj = new StructuralObject
            {
                Id = plate.Identifier.ID,
                GUID = plate.Identifier.GUID.ToString(),
                ObjectType = "ContourPlate",
                Name = plate.Name,
                Profile = plate.Profile.ProfileString,
                Material = plate.Material.MaterialString,
                Class = plate.Class,
                Finish = plate.Finish,
                PartNumber = plate.PartNumber.Prefix + plate.PartNumber.StartNumber,
                AssemblyNumber = plate.AssemblyNumber.Prefix + plate.AssemblyNumber.StartNumber,
                PartMark = plate.GetPartMark(),
                ContourPoints = new List<Point3D>()
            };

            int plPhase = 0;
            plate.GetReportProperty("PHASE", ref plPhase);
            obj.Phase = plPhase;
            
            double thickness = 0;
            plate.GetReportProperty("PROFILE.WIDTH", ref thickness);
            obj.Thickness = thickness;

            foreach (ContourPoint pt in plate.Contour.ContourPoints)
            {
                obj.ContourPoints.Add(new Point3D(pt));
            }
            return obj;
        }

        private BoltGroupData ExtractBoltGroup(BoltGroup boltGroup)
        {
            var data = new BoltGroupData
            {
                Id = boltGroup.Identifier.ID,
                GUID = boltGroup.Identifier.GUID.ToString(),
                BoltSize = boltGroup.BoltSize,
                Standard = boltGroup.BoltStandard,
                Type = boltGroup.BoltType.ToString(),
                Tolerance = boltGroup.Tolerance,
                FirstPosition = new Point3D(boltGroup.FirstPosition),
                SecondPosition = new Point3D(boltGroup.SecondPosition),
                ThreadInMaterial = boltGroup.ThreadInMaterial.ToString()
            };

            if (boltGroup.PartToBoltTo != null) data.PartToBoltToId = boltGroup.PartToBoltTo.Identifier.ID;
            if (boltGroup.PartToBeBolted != null) data.PartToBeBoltedId = boltGroup.PartToBeBolted.Identifier.ID;

            try
            {
                var positions = boltGroup.BoltPositions;
                if (positions != null)
                {
                    foreach (Point pt in positions)
                    {
                        data.Positions.Add(new Point3D(pt));
                    }
                }
            }
            catch (Exception ex)
            {
                _errors.Add($"Error extracting bolt positions for {boltGroup.Identifier.ID}: {ex.Message}");
            }

            return data;
        }
    }

    // --- Importer Implementation ---
    public class TeklaModelImporter
    {
        public bool ImportFromJson(string jsonPath, Model model)
        {
            try
            {
                string json = File.ReadAllText(jsonPath);
                ModelExportData data = JsonSerializer.Deserialize<ModelExportData>(json);
                if (data == null || data.StructuralObjects == null) return false;

                Dictionary<int, Part> partMap = new Dictionary<int, Part>();

                // 1. Create Parts (Beams, Columns, Plates)
                foreach (var obj in data.StructuralObjects)
                {
                    Part part = null;
                    if (obj.ObjectType == "ContourPlate" && obj.ContourPoints != null && obj.ContourPoints.Count > 0)
                    {
                        var cp = new ContourPlate();
                        cp.Name = obj.Name ?? "PLATE";
                        cp.Profile.ProfileString = obj.Profile ?? "PL10";
                        cp.Material.MaterialString = obj.Material ?? "S355JR";
                        cp.Class = obj.Class ?? "1";
                        foreach (var pt in obj.ContourPoints)
                        {
                            cp.AddContourPoint(new ContourPoint(new Point(pt.X, pt.Y, pt.Z), null));
                        }
                        if (cp.Insert()) part = cp;
                    }
                    else if (obj.ObjectType == "Column")
                    {
                        var col = new Beam(Beam.BeamTypeEnum.COLUMN);
                        col.Name = obj.Name ?? "COLUMN";
                        col.Profile.ProfileString = obj.Profile ?? "HEA300";
                        col.Material.MaterialString = obj.Material ?? "S355JR";
                        col.Class = obj.Class ?? "1";
                        if (obj.StartPoint != null) col.StartPoint = new Point(obj.StartPoint.X, obj.StartPoint.Y, obj.StartPoint.Z);
                        if (obj.EndPoint != null) col.EndPoint = new Point(obj.EndPoint.X, obj.EndPoint.Y, obj.EndPoint.Z);
                        if (col.Insert()) part = col;
                    }
                    else
                    {
                        var bm = new Beam();
                        bm.Name = obj.Name ?? "BEAM";
                        bm.Profile.ProfileString = obj.Profile ?? "IPE300";
                        bm.Material.MaterialString = obj.Material ?? "S355JR";
                        bm.Class = obj.Class ?? "1";
                        if (obj.StartPoint != null) bm.StartPoint = new Point(obj.StartPoint.X, obj.StartPoint.Y, obj.StartPoint.Z);
                        if (obj.EndPoint != null) bm.EndPoint = new Point(obj.EndPoint.X, obj.EndPoint.Y, obj.EndPoint.Z);
                        if (bm.Insert()) part = bm;
                    }

                    if (part != null)
                    {
                        partMap[obj.Id] = part;
                    }
                }

                // 2. Create Fittings
                if (data.Fittings != null)
                {
                    foreach (var fitData in data.Fittings)
                    {
                        if (partMap.TryGetValue(fitData.FatherId, out Part father))
                        {
                            var fit = new Fitting();
                            fit.Father = father;
                            fit.Plane = new Plane();
                            if (fitData.Origin != null) fit.Plane.Origin = new Point(fitData.Origin.X, fitData.Origin.Y, fitData.Origin.Z);
                            if (fitData.AxisX != null) fit.Plane.AxisX = new Vector(fitData.AxisX.X, fitData.AxisX.Y, fitData.AxisX.Z);
                            if (fitData.AxisY != null) fit.Plane.AxisY = new Vector(fitData.AxisY.X, fitData.AxisY.Y, fitData.AxisY.Z);
                            fit.Insert();
                        }
                    }
                }

                // 3. Create CutPlanes
                if (data.CutPlanes != null)
                {
                    foreach (var cutData in data.CutPlanes)
                    {
                        if (partMap.TryGetValue(cutData.FatherId, out Part father))
                        {
                            var cut = new CutPlane();
                            cut.Father = father;
                            cut.Plane = new Plane();
                            if (cutData.Origin != null) cut.Plane.Origin = new Point(cutData.Origin.X, cutData.Origin.Y, cutData.Origin.Z);
                            if (cutData.AxisX != null) cut.Plane.AxisX = new Vector(cutData.AxisX.X, cutData.AxisX.Y, cutData.AxisX.Z);
                            if (cutData.AxisY != null) cut.Plane.AxisY = new Vector(cutData.AxisY.X, cutData.AxisY.Y, cutData.AxisY.Z);
                            cut.Insert();
                        }
                    }
                }

                // 4. Create Welds
                if (data.Welds != null)
                {
                    foreach (var wData in data.Welds)
                    {
                        if (partMap.TryGetValue(wData.MainPartId, out Part mainPart) &&
                            partMap.TryGetValue(wData.SecondaryPartId, out Part secPart))
                        {
                            var weld = new Weld();
                            weld.MainObject = mainPart;
                            weld.SecondaryObject = secPart;
                            weld.TypeAbove = Weld.WeldTypeEnum.WELD_TYPE_FILLET;
                            weld.SizeAbove = wData.SizeAbove > 0 ? wData.SizeAbove : 6.0;
                            weld.ShopWeld = wData.ShopWeld;
                            weld.Insert();
                        }
                    }
                }

                // 5. Create BoltGroups
                if (data.BoltGroups != null)
                {
                    foreach (var bgData in data.BoltGroups)
                    {
                        if (partMap.TryGetValue(bgData.PartToBeBoltedId, out Part pBolted) &&
                            partMap.TryGetValue(bgData.PartToBoltToId, out Part pBoltTo))
                        {
                            var bArray = new BoltArray();
                            bArray.PartToBeBolted = pBolted;
                            bArray.PartToBoltTo = pBoltTo;
                            if (bgData.FirstPosition != null) bArray.FirstPosition = new Point(bgData.FirstPosition.X, bgData.FirstPosition.Y, bgData.FirstPosition.Z);
                            if (bgData.SecondPosition != null) bArray.SecondPosition = new Point(bgData.SecondPosition.X, bgData.SecondPosition.Y, bgData.SecondPosition.Z);
                            bArray.BoltSize = bgData.BoltSize > 0 ? bgData.BoltSize : 20.0;
                            bArray.BoltStandard = !string.IsNullOrEmpty(bgData.Standard) ? bgData.Standard : "A325N";
                            bArray.Tolerance = bgData.Tolerance > 0 ? bgData.Tolerance : 2.0;
                            bArray.AddBoltDistX(75.0);
                            bArray.Insert();
                        }
                    }
                }

                model.CommitChanges("NexTructures Model Ingestion");
                return true;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"Error importing model from JSON: {ex.Message}");
                return false;
            }
        }
    }

    // --- Metadata Manager ---
    public class TeklaMetadataManager
    {
        public ProjectInfoData ReadProjectInfo(Model model)
        {
            try
            {
                ProjectInfo pi = model.GetProjectInfo();
                var data = new ProjectInfoData
                {
                    Name = pi.Name,
                    Number = pi.ProjectNumber,
                    Designer = pi.Designer,
                    Description = pi.Description,
                    Builder = pi.Builder,
                    Location = pi.Location,
                    Address = pi.Address,
                    Town = pi.Town,
                    Region = pi.Region,
                    PostalCode = pi.PostalCode,
                    Country = pi.Country,
                    Info1 = pi.Info1,
                    Info2 = pi.Info2,
                    GUID = ""
                };
                return data;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"Error reading ProjectInfo: {ex.Message}");
                return new ProjectInfoData();
            }
        }

        public bool UpdateProjectInfo(Model model, string designer, string info1, string info2)
        {
            try
            {
                ProjectInfo pi = model.GetProjectInfo();
                bool modified = false;

                if (!string.IsNullOrEmpty(designer))
                {
                    pi.Designer = designer;
                    modified = true;
                }
                if (!string.IsNullOrEmpty(info1))
                {
                    pi.Info1 = info1;
                    modified = true;
                }
                if (!string.IsNullOrEmpty(info2))
                {
                    pi.Info2 = info2;
                    modified = true;
                }

                if (modified)
                {
                    bool result = pi.Modify();
                    if (result)
                    {
                        model.CommitChanges("OpenBIM metadata update");
                        return true;
                    }
                }
                return false;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"Error updating ProjectInfo: {ex.Message}");
                return false;
            }
        }

        // Client ProjectInfo must never be overwritten with tool branding.
    }

    // --- Plugin Runner ---
    public class TeklaPluginRunner
    {
        public bool LoadAndExecutePlugin(string dllPath, string className)
        {
            try
            {
                if (!File.Exists(dllPath))
                {
                    Console.Error.WriteLine($"Plugin DLL not found at: {dllPath}");
                    return false;
                }

                System.Reflection.Assembly pluginAssembly = System.Reflection.Assembly.LoadFrom(dllPath);
                Type type = pluginAssembly.GetType(className);
                
                if (type == null)
                {
                    Console.Error.WriteLine($"Class {className} not found in {dllPath}.");
                    return false;
                }

                MethodInfo runMethod = type.GetMethod("Run", BindingFlags.Public | BindingFlags.Static | BindingFlags.Instance);
                if (runMethod == null)
                {
                    Console.Error.WriteLine($"Run() method not found in class {className}.");
                    return false;
                }

                object instance = null;
                if (!runMethod.IsStatic)
                {
                    instance = Activator.CreateInstance(type);
                }

                runMethod.Invoke(instance, null);
                return true;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"Error executing plugin {className}: {ex.Message}");
                return false;
            }
        }
    }
}
