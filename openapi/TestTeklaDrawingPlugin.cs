using System;
using Tekla.Structures.Geometry3d;
using Tekla.Structures.Model;
using Tekla.Structures.Drawing;

namespace TestTeklaDrawingPlugin
{
    class Program
    {
        static int Main(string[] args)
        {
            Console.WriteLine("[DrawingPlugin] Initializing Tekla Drawing Open API plugin...");
            var model = new Model();
            if (!model.GetConnectionStatus())
            {
                Console.WriteLine("[DrawingPlugin] ERROR: Model is not connected!");
                return 1;
            }

            var drawingHandler = new DrawingHandler();
            var dwgEnum = drawingHandler.GetDrawings();
            Console.WriteLine(string.Format("[DrawingPlugin] Drawings count: {0}", dwgEnum.GetSize()));

            var activeDwg = drawingHandler.GetActiveDrawing();
            if (activeDwg != null)
            {
                Console.WriteLine(string.Format("[DrawingPlugin] Active drawing: {0}", activeDwg.Name));
            }

            var sheet = activeDwg != null ? activeDwg.GetSheet() : new ContainerView();

            // 1. Insert Text
            var text = new Text(sheet, new Point(100, 200, 0), "LEVEL +3000 TOP OF STEEL");
            bool textOk = text.Insert();
            Console.WriteLine(string.Format("[DrawingPlugin] Insert Text: {0}", textOk ? "OK" : "FAILED"));

            // 2. Insert Line
            var line = new Line(sheet, new Point(0, 0, 0), new Point(1000, 0, 0));
            bool lineOk = line.Insert();
            Console.WriteLine(string.Format("[DrawingPlugin] Insert Line: {0}", lineOk ? "OK" : "FAILED"));

            // 3. Insert StraightDimensionSet
            var dim = new StraightDimensionSet
            {
                StartPoint = new Point(0, 0, 0),
                EndPoint = new Point(6000, 0, 0),
                Distance = 300.0
            };
            bool dimOk = dim.Insert();
            Console.WriteLine(string.Format("[DrawingPlugin] Insert Dimension: {0}", dimOk ? "OK" : "FAILED"));

            // 4. Close Active Drawing
            bool closeOk = drawingHandler.CloseActiveDrawing(true);
            Console.WriteLine(string.Format("[DrawingPlugin] Close Drawing: {0}", closeOk ? "OK" : "FAILED"));

            if (textOk && lineOk && dimOk)
            {
                Console.WriteLine("PASS: Tekla Drawing Open API executed successfully.");
                return 0;
            }

            Console.WriteLine("FAIL: One or more drawing operations failed.");
            return 2;
        }
    }
}
