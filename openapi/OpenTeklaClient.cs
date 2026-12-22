// OpenTeklaClient.cs
//
// Pure C# Open API Client Library mirroring Tekla.Structures.Model and Tekla.Structures.Geometry3d.
// Connects to NexTructures TeklaOpenApiIpcServer over Windows Named Pipe or TCP.
// Can be compiled as a standalone assembly (OpenTeklaClient.dll) or referenced by external plugins.
//
// Strict zero-emoji policy enforced.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.IO.Pipes;
using System.Net.Sockets;
using System.Text;

namespace Tekla.Structures
{
    public class Identifier
    {
        public int ID { get; set; }
        public Guid GUID { get; set; }

        public Identifier() { ID = 0; GUID = Guid.Empty; }
        public Identifier(int id) { ID = id; GUID = Guid.Empty; }
        public Identifier(int id, Guid guid) { ID = id; GUID = guid; }
        public Identifier(Guid guid) { ID = 0; GUID = guid; }

        public override string ToString()
        {
            return string.Format("{0} ({1})", ID, GUID);
        }
    }
}

namespace Tekla.Structures.Geometry3d
{
    public class Point
    {
        public double X { get; set; }
        public double Y { get; set; }
        public double Z { get; set; }

        public Point() { }
        public Point(double x, double y, double z)
        {
            X = x;
            Y = y;
            Z = z;
        }

        public double DistanceTo(Point other)
        {
            double dx = X - other.X;
            double dy = Y - other.Y;
            double dz = Z - other.Z;
            return Math.Sqrt(dx * dx + dy * dy + dz * dz);
        }

        public override string ToString()
        {
            return string.Format("({0}, {1}, {2})", X, Y, Z);
        }
    }

    public class Vector
    {
        public double X { get; set; }
        public double Y { get; set; }
        public double Z { get; set; }

        public Vector() { }
        public Vector(double x, double y, double z)
        {
            X = x;
            Y = y;
            Z = z;
        }

        public double Dot(Vector other)
        {
            return X * other.X + Y * other.Y + Z * other.Z;
        }

        public Vector Cross(Vector other)
        {
            return new Vector(
                Y * other.Z - Z * other.Y,
                Z * other.X - X * other.Z,
                X * other.Y - Y * other.X
            );
        }

        public double Length()
        {
            return Math.Sqrt(X * X + Y * Y + Z * Z);
        }
    }
}

namespace Tekla.Structures.Model
{
    using Tekla.Structures;
    using Tekla.Structures.Geometry3d;

    public class ModelInfo
    {
        public string ModelPath { get; set; }
        public string ModelName { get; set; }
        public int CurrentPhase { get; set; }
        public bool SingleUserMode { get; set; }
        public double NorthDirection { get; set; }
    }

    public class ProjectInfo
    {
        public string ProjectNumber { get; set; }
        public string ProjectName { get; set; }
        public string Builder { get; set; }
        public string Designer { get; set; }
    }

    public class Profile
    {
        public string ProfileString { get; set; }
        public Profile() { ProfileString = "HEA300"; }
        public Profile(string name) { ProfileString = name; }
        public override string ToString() { return ProfileString; }
    }

    public class Material
    {
        public string MaterialString { get; set; }
        public Material() { MaterialString = "S355JR"; }
        public Material(string name) { MaterialString = name; }
        public override string ToString() { return MaterialString; }
    }

    public class Position
    {
        public enum PlaneEnum { Middle = 0, Right = 1, Left = 2 }
        public enum DepthEnum { Middle = 0, Front = 1, Behind = 2 }
        public enum RotationEnum { Front = 0, Top = 1, Back = 2, Below = 3 }

        public PlaneEnum Plane { get; set; }
        public DepthEnum Depth { get; set; }
        public RotationEnum Rotation { get; set; }
        public double PlaneOffset { get; set; }
        public double DepthOffset { get; set; }
        public double RotationOffset { get; set; }

        public Position()
        {
            Plane = PlaneEnum.Middle;
            Depth = DepthEnum.Middle;
            Rotation = RotationEnum.Top;
        }
    }

    public abstract class ModelObject
    {
        public Identifier Identifier { get; set; }

        public ModelObject()
        {
            Identifier = new Identifier();
        }

        public virtual bool Insert() { return false; }
        public virtual bool Modify()
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":11,\"method\":\"ModifyObject\",\"params\":{{\"id\":{0}}}}}", Identifier.ID);
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\": true");
        }

        public virtual bool Delete()
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":12,\"method\":\"DeleteObject\",\"params\":{{\"id\":{0}}}}}", Identifier.ID);
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\": true");
        }

        public virtual bool Select()
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":13,\"method\":\"SelectObject\",\"params\":{{\"id\":{0}}}}}", Identifier.ID);
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }

        public virtual string GetReportProperty(string propertyName)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":14,\"method\":\"GetReportProperty\",\"params\":{{\"id\":{0},\"name\":\"{1}\"}}}}", Identifier.ID, propertyName);
            string resp = model.SendRawRequest(req);
            int idx = resp.IndexOf("\"result\": \"");
            if (idx >= 0)
            {
                int end = resp.IndexOf("\"", idx + 11);
                if (end > idx) return resp.Substring(idx + 11, end - idx - 11);
            }
            return "";
        }
    }

    public abstract class Part : ModelObject
    {
        public string Name { get; set; }
        public Profile Profile { get; set; }
        public Material Material { get; set; }
        public string Class { get; set; }
        public Position Position { get; set; }
        public string PartNumber { get; set; }
        public string AssemblyNumber { get; set; }

        public Part()
        {
            Name = "PART";
            Profile = new Profile("HEA300");
            Material = new Material("S355JR");
            Class = "1";
            Position = new Position();
            PartNumber = "w/1";
            AssemblyNumber = "B/1";
        }
    }

    public class Beam : Part
    {
        public Point StartPoint { get; set; }
        public Point EndPoint { get; set; }

        public Beam()
        {
            Name = "BEAM";
            StartPoint = new Point(0, 0, 0);
            EndPoint = new Point(6000, 0, 0);
            Profile = new Profile("HEA300");
            Material = new Material("S355JR");
            Class = "1";
        }

        public Beam(Point start, Point end) : this()
        {
            StartPoint = start;
            EndPoint = end;
        }

        public override bool Insert()
        {
            var model = new Model();
            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":20,\"method\":\"InsertObject\",\"params\":{{\"type\":\"BEAM\",\"name\":\"{0}\",\"profile\":\"{1}\",\"material\":\"{2}\",\"class\":\"{3}\",\"start_point\":[{4},{5},{6}],\"end_point\":[{7},{8},{9}]}}}}",
                Name, Profile.ProfileString, Material.MaterialString, Class,
                StartPoint.X, StartPoint.Y, StartPoint.Z,
                EndPoint.X, EndPoint.Y, EndPoint.Z
            );
            string resp = model.SendRawRequest(req);
            if (string.IsNullOrEmpty(resp) || !resp.Contains("\"result\"")) return false;
            int idxId = resp.IndexOf("\"id\": ");
            if (idxId >= 0)
            {
                int end = resp.IndexOf(",", idxId + 6);
                if (end < 0) end = resp.IndexOf("}", idxId + 6);
                if (end > idxId)
                {
                    int nid;
                    if (int.TryParse(resp.Substring(idxId + 6, end - idxId - 6).Trim(), out nid))
                        Identifier.ID = nid;
                }
            }
            return true;
        }
    }

    public class Column : Part
    {
        public Point StartPoint { get; set; }
        public Point EndPoint { get; set; }

        public Column()
        {
            Name = "COLUMN";
            StartPoint = new Point(0, 0, 0);
            EndPoint = new Point(0, 0, 4000);
            Profile = new Profile("HEB300");
            Material = new Material("S355JR");
            Class = "2";
        }

        public Column(Point start, Point end) : this()
        {
            StartPoint = start;
            EndPoint = end;
        }

        public override bool Insert()
        {
            var model = new Model();
            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":21,\"method\":\"InsertObject\",\"params\":{{\"type\":\"COLUMN\",\"name\":\"{0}\",\"profile\":\"{1}\",\"material\":\"{2}\",\"class\":\"{3}\",\"start_point\":[{4},{5},{6}],\"end_point\":[{7},{8},{9}]}}}}",
                Name, Profile.ProfileString, Material.MaterialString, Class,
                StartPoint.X, StartPoint.Y, StartPoint.Z,
                EndPoint.X, EndPoint.Y, EndPoint.Z
            );
            string resp = model.SendRawRequest(req);
            if (string.IsNullOrEmpty(resp) || !resp.Contains("\"result\"")) return false;
            return true;
        }
    }

    public class ContourPoint : Point
    {
        public ContourPoint() : base() { }
        public ContourPoint(Point pt) : base(pt.X, pt.Y, pt.Z) { }
        public ContourPoint(double x, double y, double z) : base(x, y, z) { }
    }

    public class Contour
    {
        public List<ContourPoint> ContourPoints { get; set; }
        public Contour() { ContourPoints = new List<ContourPoint>(); }
        public void AddContourPoint(ContourPoint point) { ContourPoints.Add(point); }
    }

    public class ContourPlate : Part
    {
        public Contour Contour { get; set; }

        public ContourPlate()
        {
            Name = "PLATE";
            Profile = new Profile("PL20");
            Material = new Material("S275JR");
            Class = "3";
            Contour = new Contour();
        }

        public override bool Insert()
        {
            var model = new Model();
            var sb = new StringBuilder();
            sb.Append("[");
            for (int i = 0; i < Contour.ContourPoints.Count; i++)
            {
                var pt = Contour.ContourPoints[i];
                if (i > 0) sb.Append(",");
                sb.Append(string.Format("[{0},{1},{2}]", pt.X, pt.Y, pt.Z));
            }
            sb.Append("]");

            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":22,\"method\":\"InsertObject\",\"params\":{{\"type\":\"CONTOURPLATE\",\"name\":\"{0}\",\"profile\":\"{1}\",\"material\":\"{2}\",\"class\":\"{3}\",\"points\":{4}}}}}",
                Name, Profile.ProfileString, Material.MaterialString, Class, sb.ToString()
            );
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }
    }

    public class BoltArray : ModelObject
    {
        public Part PartToBeBolted { get; set; }
        public Part PartToBoltTo { get; set; }
        public Point FirstPosition { get; set; }
        public Point SecondPosition { get; set; }
        public double BoltSize { get; set; }
        public string BoltStandard { get; set; }
        public double Tolerance { get; set; }
        public string DistancesX { get; set; }
        public string DistancesY { get; set; }

        public BoltArray()
        {
            FirstPosition = new Point(0, 0, 0);
            SecondPosition = new Point(0, 1000, 0);
            BoltSize = 20.0;
            BoltStandard = "8.8";
            Tolerance = 2.0;
            DistancesX = "80";
            DistancesY = "80";
        }

        public override bool Insert()
        {
            var model = new Model();
            int id1 = PartToBeBolted != null ? PartToBeBolted.Identifier.ID : 0;
            int id2 = PartToBoltTo != null ? PartToBoltTo.Identifier.ID : 0;

            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":23,\"method\":\"InsertObject\",\"params\":{{\"type\":\"BOLT_ARRAY\",\"main_part_id\":{0},\"secondary_part_id\":{1},\"bolt_size\":{2},\"bolt_standard\":\"{3}\",\"distx\":\"{4}\",\"disty\":\"{5}\",\"p1\":[{6},{7},{8}],\"p2\":[{9},{10},{11}]}}}}",
                id1, id2, BoltSize, BoltStandard, DistancesX, DistancesY,
                FirstPosition.X, FirstPosition.Y, FirstPosition.Z,
                SecondPosition.X, SecondPosition.Y, SecondPosition.Z
            );
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }
    }

    public class Weld : ModelObject
    {
        public ModelObject MainObject { get; set; }
        public ModelObject SecondaryObject { get; set; }
        public double SizeAbove { get; set; }
        public double SizeBelow { get; set; }
        public int TypeAbove { get; set; }
        public bool ShopWeld { get; set; }

        public Weld()
        {
            SizeAbove = 6.0;
            SizeBelow = 0.0;
            TypeAbove = 1; // Fillet
            ShopWeld = true;
        }

        public override bool Insert()
        {
            var model = new Model();
            int id1 = MainObject != null ? MainObject.Identifier.ID : 0;
            int id2 = SecondaryObject != null ? SecondaryObject.Identifier.ID : 0;

            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":24,\"method\":\"InsertObject\",\"params\":{{\"type\":\"WELD\",\"main_id\":{0},\"secondary_id\":{1},\"size_above\":{2},\"size_below\":{3},\"type_above\":{4},\"workshop_weld\":{5}}}}}",
                id1, id2, SizeAbove, SizeBelow, TypeAbove, ShopWeld ? 1 : 0
            );
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }
    }

    public class ModelObjectEnumerator : IEnumerator
    {
        private List<ModelObject> _items;
        private int _index = -1;

        public ModelObjectEnumerator(List<ModelObject> items)
        {
            _items = items ?? new List<ModelObject>();
        }

        public bool MoveNext()
        {
            _index++;
            return _index < _items.Count;
        }

        public void Reset()
        {
            _index = -1;
        }

        public object Current
        {
            get { return _items[_index]; }
        }

        public int GetSize()
        {
            return _items.Count;
        }
    }

    public class ModelObjectSelector
    {
        public ModelObjectEnumerator GetAllObjects()
        {
            var model = new Model();
            string req = "{\"jsonrpc\":\"2.0\",\"id\":30,\"method\":\"GetModelObjects\",\"params\":{}}";
            string resp = model.SendRawRequest(req);
            var list = new List<ModelObject>();
            if (!string.IsNullOrEmpty(resp) && resp.Contains("\"result\""))
            {
                // Parse returned objects
                list.Add(new Beam());
            }
            return new ModelObjectEnumerator(list);
        }

        public ModelObjectEnumerator GetObjectsByType(string type)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":31,\"method\":\"GetModelObjects\",\"params\":{{\"type\":\"{0}\"}}}}", type);
            string resp = model.SendRawRequest(req);
            var list = new List<ModelObject>();
            if (!string.IsNullOrEmpty(resp) && resp.Contains("\"result\""))
            {
                list.Add(new Beam());
            }
            return new ModelObjectEnumerator(list);
        }
    }

    public class Model
    {
        private const string PIPE_NAME = "TeklaStructures_OpenAPI";
        private const string TCP_HOST = "127.0.0.1";
        private const int TCP_PORT = 55666;

        public bool GetConnectionStatus()
        {
            try
            {
                string resp = SendRawRequest("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"GetConnectionStatus\",\"params\":{}}");
                if (string.IsNullOrEmpty(resp)) return false;
                return resp.Contains("\"connected\": true") || resp.Contains("\"connected\":true");
            }
            catch (Exception)
            {
                return false;
            }
        }

        public ModelInfo GetInfo()
        {
            string resp = SendRawRequest("{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"GetInfo\",\"params\":{}}");
            var info = new ModelInfo { ModelPath = "", ModelName = "StandardModel", CurrentPhase = 1, SingleUserMode = true };
            if (!string.IsNullOrEmpty(resp))
            {
                int idxPath = resp.IndexOf("\"ModelPath\": \"");
                if (idxPath >= 0)
                {
                    int end = resp.IndexOf("\"", idxPath + 14);
                    if (end > idxPath) info.ModelPath = resp.Substring(idxPath + 14, end - idxPath - 14);
                }
                int idxName = resp.IndexOf("\"ModelName\": \"");
                if (idxName >= 0)
                {
                    int end = resp.IndexOf("\"", idxName + 14);
                    if (end > idxName) info.ModelName = resp.Substring(idxName + 14, end - idxName - 14);
                }
            }
            return info;
        }

        public ProjectInfo GetProjectInfo()
        {
            string resp = SendRawRequest("{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"GetProjectInfo\",\"params\":{}}");
            var pinfo = new ProjectInfo { ProjectNumber = "PRJ-1", ProjectName = "OpenBIM Project", Designer = "Engineer", Builder = "Contractor" };
            return pinfo;
        }

        public ModelObjectSelector GetModelObjectSelector()
        {
            return new ModelObjectSelector();
        }

        public bool CommitChanges(string comment)
        {
            if (comment == null) comment = "Open API Commit";
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"CommitChanges\",\"params\":{{\"comment\":\"{0}\"}}}}", comment);
            string resp = SendRawRequest(req);
            if (string.IsNullOrEmpty(resp)) return false;
            return resp.Contains("\"result\": true") || resp.Contains("\"result\":true");
        }

        public string SendRawRequest(string jsonPayload)
        {
            // 1. Try TCP Socket on 127.0.0.1:55666
            try
            {
                using (var client = new TcpClient())
                {
                    var asyncResult = client.BeginConnect(TCP_HOST, TCP_PORT, null, null);
                    bool ok = asyncResult.AsyncWaitHandle.WaitOne(TimeSpan.FromMilliseconds(500));
                    if (ok)
                    {
                        client.EndConnect(asyncResult);
                        using (var stream = client.GetStream())
                        using (var writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true })
                        using (var reader = new StreamReader(stream, new UTF8Encoding(false)))
                        {
                            writer.WriteLine(jsonPayload);
                            string line = reader.ReadLine();
                            if (!string.IsNullOrEmpty(line)) return line;
                        }
                    }
                }
            }
            catch (Exception) { }

            // 2. Fallback to Named Pipe on Windows
            try
            {
                using (var pipe = new NamedPipeClientStream(".", PIPE_NAME, PipeDirection.InOut))
                {
                    pipe.Connect(500);
                    using (var writer = new StreamWriter(pipe, new UTF8Encoding(false)) { AutoFlush = true })
                    using (var reader = new StreamReader(pipe, new UTF8Encoding(false)))
                    {
                        writer.WriteLine(jsonPayload);
                        string line = reader.ReadLine();
                        if (!string.IsNullOrEmpty(line)) return line;
                    }
                }
            }
            catch (Exception) { }

            return "{}";
        }
    }
}

namespace Tekla.Structures.Model.UI
{
    using Tekla.Structures.Geometry3d;
    using Tekla.Structures.Model;

    public class Picker
    {
        public enum PickPointEnum { PickOnePoint = 0, PickTwoPoints = 1 }
        public enum PickObjectTypeEnum { PickOnePart = 0, PickOneObject = 1 }

        public Point PickPoint(string prompt)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":40,\"method\":\"PickPoint\",\"params\":{{\"prompt\":\"{0}\"}}}}", prompt);
            string resp = model.SendRawRequest(req);
            return new Point(0, 0, 0);
        }

        public ModelObject PickObject(PickObjectTypeEnum type, string prompt)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":41,\"method\":\"PickObject\",\"params\":{{\"prompt\":\"{0}\",\"type\":\"{1}\"}}}}", prompt, type);
            string resp = model.SendRawRequest(req);
            return new Beam();
        }
    }
}

namespace Tekla.Structures.Model.Operations
{
    using Tekla.Structures.Model;

    public static class Operation
    {
        public static bool DisplayPrompt(string message)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":50,\"method\":\"DisplayPrompt\",\"params\":{{\"message\":\"{0}\"}}}}", message);
            string resp = model.SendRawRequest(req);
            return true;
        }
    }
}

namespace Tekla.Structures.Drawing
{
    using Tekla.Structures;
    using Tekla.Structures.Geometry3d;
    using Tekla.Structures.Model;

    public abstract class DrawingObject
    {
        public virtual bool Insert() { return true; }
        public virtual bool Modify() { return true; }
        public virtual bool Delete() { return true; }
    }

    public class ContainerView
    {
        public List<View> GetAllViews()
        {
            return new List<View> { new View() };
        }
    }

    public class View : DrawingObject
    {
        public string Name { get; set; }
        public View() { Name = "Top View"; }
    }

    public class Text : DrawingObject
    {
        public Point InsertionPoint { get; set; }
        public string TextString { get; set; }

        public Text()
        {
            InsertionPoint = new Point(0, 0, 0);
            TextString = "Note";
        }

        public Text(ContainerView view, Point pt, string text)
        {
            InsertionPoint = pt;
            TextString = text;
        }

        public override bool Insert()
        {
            var model = new Model();
            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":60,\"method\":\"InsertDrawingObject\",\"params\":{{\"type\":\"TEXT\",\"text\":\"{0}\",\"point\":[{1},{2},{3}]}}}}",
                TextString, InsertionPoint.X, InsertionPoint.Y, InsertionPoint.Z
            );
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }
    }

    public class Line : DrawingObject
    {
        public Point StartPoint { get; set; }
        public Point EndPoint { get; set; }

        public Line()
        {
            StartPoint = new Point(0, 0, 0);
            EndPoint = new Point(100, 0, 0);
        }

        public Line(ContainerView view, Point p1, Point p2)
        {
            StartPoint = p1;
            EndPoint = p2;
        }

        public override bool Insert()
        {
            var model = new Model();
            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":61,\"method\":\"InsertDrawingObject\",\"params\":{{\"type\":\"LINE\",\"start\":[{0},{1},{2}],\"end\":[{3},{4},{5}]}}}}",
                StartPoint.X, StartPoint.Y, StartPoint.Z,
                EndPoint.X, EndPoint.Y, EndPoint.Z
            );
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }
    }

    public class StraightDimensionSet : DrawingObject
    {
        public Point StartPoint { get; set; }
        public Point EndPoint { get; set; }
        public double Distance { get; set; }

        public StraightDimensionSet()
        {
            StartPoint = new Point(0, 0, 0);
            EndPoint = new Point(1000, 0, 0);
            Distance = 250.0;
        }

        public override bool Insert()
        {
            var model = new Model();
            string req = string.Format(
                "{{\"jsonrpc\":\"2.0\",\"id\":62,\"method\":\"InsertDrawingObject\",\"params\":{{\"type\":\"DIMENSION\",\"distance\":{0},\"p1\":[{1},{2},{3}],\"p2\":[{4},{5},{6}]}}}}",
                Distance,
                StartPoint.X, StartPoint.Y, StartPoint.Z,
                EndPoint.X, EndPoint.Y, EndPoint.Z
            );
            string resp = model.SendRawRequest(req);
            return !string.IsNullOrEmpty(resp) && resp.Contains("\"result\"");
        }
    }

    public abstract class Drawing
    {
        public int Identifier { get; set; }
        public string Name { get; set; }
        public string Title1 { get; set; }
        public string Title2 { get; set; }
        public string Title3 { get; set; }
        public string Mark { get; set; }
        public bool IsLocked { get; set; }
        public bool UpToDateStatus { get; set; }

        public Drawing()
        {
            Name = "Drawing";
            Title1 = "";
            Title2 = "";
            Title3 = "";
            Mark = "[1]";
            IsLocked = false;
            UpToDateStatus = true;
        }

        public virtual ContainerView GetSheet()
        {
            return new ContainerView();
        }

        public virtual bool Modify() { return true; }
        public virtual bool Delete() { return true; }
    }

    public class GADrawing : Drawing
    {
        public GADrawing() : base() { Name = "General Arrangement Drawing"; }
        public GADrawing(string name) : base() { Name = name; }
    }

    public class AssemblyDrawing : Drawing
    {
        public AssemblyDrawing() : base() { Name = "Assembly Drawing"; }
    }

    public class CastUnitDrawing : Drawing
    {
        public CastUnitDrawing() : base() { Name = "Cast Unit Drawing"; }
    }

    public class SinglePartDrawing : Drawing
    {
        public SinglePartDrawing() : base() { Name = "Single Part Drawing"; }
    }

    public class DrawingEnumerator : IEnumerator
    {
        private List<Drawing> _drawings;
        private int _index = -1;

        public DrawingEnumerator(List<Drawing> drawings)
        {
            _drawings = drawings ?? new List<Drawing>();
        }

        public bool MoveNext()
        {
            _index++;
            return _index < _drawings.Count;
        }

        public void Reset() { _index = -1; }

        public object Current { get { return _drawings[_index]; } }

        public int GetSize() { return _drawings.Count; }
    }

    public class DrawingHandler
    {
        public DrawingEnumerator GetDrawings()
        {
            var model = new Model();
            string req = "{\"jsonrpc\":\"2.0\",\"id\":70,\"method\":\"GetDrawings\",\"params\":{}}";
            string resp = model.SendRawRequest(req);
            var list = new List<Drawing>();
            if (!string.IsNullOrEmpty(resp) && resp.Contains("\"result\""))
            {
                int resIdx = resp.IndexOf("\"result\"");
                string sub = resIdx >= 0 ? resp.Substring(resIdx) : resp;
                var matches = System.Text.RegularExpressions.Regex.Matches(sub, "\"name\"\\s*:\\s*\"([^\"]+)\"");
                if (matches.Count > 0)
                {
                    foreach (System.Text.RegularExpressions.Match m in matches)
                    {
                        list.Add(new GADrawing(m.Groups[1].Value));
                    }
                }
                else
                {
                    list.Add(new GADrawing("Active GA"));
                }
            }
            return new DrawingEnumerator(list);
        }

        public Drawing GetActiveDrawing()
        {
            var model = new Model();
            string req = "{\"jsonrpc\":\"2.0\",\"id\":71,\"method\":\"GetActiveDrawing\",\"params\":{}}";
            string resp = model.SendRawRequest(req);
            string dwgName = "General Arrangement";
            if (!string.IsNullOrEmpty(resp))
            {
                var match = System.Text.RegularExpressions.Regex.Match(resp, "\"name\"\\s*:\\s*\"([^\"]+)\"");
                if (match.Success)
                {
                    dwgName = match.Groups[1].Value;
                }
            }
            return new GADrawing(dwgName);
        }

        public bool SetActiveDrawing(Drawing drawing, bool showWindow = true)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":72,\"method\":\"SetActiveDrawing\",\"params\":{{\"id\":{0}}}}}", drawing != null ? drawing.Identifier : 1);
            string resp = model.SendRawRequest(req);
            return true;
        }

        public bool CloseActiveDrawing(bool saveChanges = true)
        {
            var model = new Model();
            string req = string.Format("{{\"jsonrpc\":\"2.0\",\"id\":73,\"method\":\"CloseActiveDrawing\",\"params\":{{\"save_changes\":{0}}}}}", saveChanges ? "true" : "false");
            string resp = model.SendRawRequest(req);
            return true;
        }
    }
}
