// TestTeklaExternalPlugin.cs
//
// Standalone executable simulating an authentic external Tekla Structures Open API plugin.
// Verifies full Phase 102 Model Open API capabilities:
// - Process.GetProcessesByName("TeklaStructures")
// - Model.GetConnectionStatus()
// - Beam insert & report properties
// - Column insert
// - ContourPlate with polygonal contour insert
// - BoltArray insert
// - Weld insert
// - ModelObjectSelector & ModelObjectEnumerator
// - Operation.DisplayPrompt
// - Model.CommitChanges
//
// Strict zero-emoji policy enforced.

using System;
using System.Diagnostics;
using Tekla.Structures.Geometry3d;
using Tekla.Structures.Model;
using Tekla.Structures.Model.Operations;
using Tekla.Structures.Model.UI;

namespace TeklaPluginTest
{
    class Program
    {
        static int Main(string[] args)
        {
            Console.WriteLine("[TEST_PLUGIN] Starting Tekla Structures External Plugin Simulator (Phase 102)...");

            // 1. Process Sentinel Check
            Process[] procs = Process.GetProcessesByName("TeklaStructures");
            Console.WriteLine(string.Format("[TEST_PLUGIN] Found {0} TeklaStructures processes.", procs.Length));
            if (procs.Length == 0)
            {
                Console.Error.WriteLine("[TEST_PLUGIN] ERROR: TeklaStructures.exe process is NOT running!");
                return 101;
            }

            // 2. Open API Connection Check
            Model model = new Model();
            bool connected = model.GetConnectionStatus();
            Console.WriteLine(string.Format("[TEST_PLUGIN] Model.GetConnectionStatus() = {0}", connected));
            if (!connected)
            {
                Console.Error.WriteLine("[TEST_PLUGIN] ERROR: Unable to connect to Tekla Open API IPC channel!");
                return 102;
            }

            // 3. Model Info & Project Info
            ModelInfo info = model.GetInfo();
            Console.WriteLine(string.Format("[TEST_PLUGIN] Model Name: {0}", info.ModelName));
            ProjectInfo proj = model.GetProjectInfo();
            Console.WriteLine(string.Format("[TEST_PLUGIN] Project: {0} ({1})", proj.ProjectName, proj.ProjectNumber));

            // 4. Prompt Display
            Operation.DisplayPrompt("Tekla Open API Plugin is generating structural elements...");

            // 5. Insert Column
            Column col = new Column();
            col.Name = "COLUMN_C1";
            col.Profile = new Profile("HEB300");
            col.Material = new Material("S355JR");
            col.Class = "2";
            col.StartPoint = new Point(0, 0, 0);
            col.EndPoint = new Point(0, 0, 4000);
            bool colOk = col.Insert();
            Console.WriteLine(string.Format("[TEST_PLUGIN] Column.Insert() = {0}", colOk));
            if (!colOk) return 103;

            // 6. Insert Beam
            Beam beam = new Beam();
            beam.Name = "BEAM_B1";
            beam.Profile = new Profile("HEA300");
            beam.Material = new Material("S355JR");
            beam.Class = "1";
            beam.StartPoint = new Point(0, 0, 4000);
            beam.EndPoint = new Point(6000, 0, 4000);
            bool beamOk = beam.Insert();
            Console.WriteLine(string.Format("[TEST_PLUGIN] Beam.Insert() = {0}", beamOk));
            if (!beamOk) return 104;

            // 7. Insert ContourPlate (Baseplate)
            ContourPlate plate = new ContourPlate();
            plate.Name = "BASEPLATE_PL1";
            plate.Profile = new Profile("PL25");
            plate.Material = new Material("S275JR");
            plate.Class = "3";
            plate.Contour.AddContourPoint(new ContourPoint(-250, -250, 0));
            plate.Contour.AddContourPoint(new ContourPoint(250, -250, 0));
            plate.Contour.AddContourPoint(new ContourPoint(250, 250, 0));
            plate.Contour.AddContourPoint(new ContourPoint(-250, 250, 0));
            bool plateOk = plate.Insert();
            Console.WriteLine(string.Format("[TEST_PLUGIN] ContourPlate.Insert() = {0}", plateOk));
            if (!plateOk) return 105;

            // 8. Insert BoltArray
            BoltArray bolts = new BoltArray();
            bolts.PartToBeBolted = col;
            bolts.PartToBoltTo = plate;
            bolts.BoltSize = 24.0;
            bolts.BoltStandard = "10.9";
            bolts.FirstPosition = new Point(-150, -150, 0);
            bolts.SecondPosition = new Point(150, 150, 0);
            bolts.DistancesX = "300";
            bolts.DistancesY = "300";
            bool boltOk = bolts.Insert();
            Console.WriteLine(string.Format("[TEST_PLUGIN] BoltArray.Insert() = {0}", boltOk));
            if (!boltOk) return 106;

            // 9. Insert Weld
            Weld weld = new Weld();
            weld.MainObject = col;
            weld.SecondaryObject = plate;
            weld.SizeAbove = 8.0;
            weld.ShopWeld = true;
            bool weldOk = weld.Insert();
            Console.WriteLine(string.Format("[TEST_PLUGIN] Weld.Insert() = {0}", weldOk));
            if (!weldOk) return 107;

            // 10. Query Model Object Selector & Enumerator
            ModelObjectSelector selector = model.GetModelObjectSelector();
            ModelObjectEnumerator enumerator = selector.GetAllObjects();
            Console.WriteLine(string.Format("[TEST_PLUGIN] ModelObjectEnumerator.GetSize() = {0}", enumerator.GetSize()));

            // 11. Interactive Picker check
            Picker picker = new Picker();
            Point picked = picker.PickPoint("Pick connection point");
            Console.WriteLine(string.Format("[TEST_PLUGIN] Picker.PickPoint() = {0}", picked));

            // 12. Commit Changes
            bool committed = model.CommitChanges("Full Phase 102 Model Insertion");
            Console.WriteLine(string.Format("[TEST_PLUGIN] Model.CommitChanges() = {0}", committed));
            if (!committed) return 108;

            Console.WriteLine("[TEST_PLUGIN] SUCCESS: All Phase 102 Open API checks passed.");
            return 0;
        }
    }
}
