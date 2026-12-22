// TeklaPluginScanner.cs
//
// High-performance .NET Assembly Scanner for authentic Tekla Structures plugins and extensions.
// Scans DLL assemblies in 2022.0/bin/plugins, Environments/common/extensions, and custom directories.
// Identifies types deriving from PluginBase or annotated with [Plugin(...)].
//
// Strict zero-emoji policy enforced.

using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;

namespace OpenBIM.OpenAPI
{
    public class PluginMetadata
    {
        public string Name { get; set; }
        public string ClassName { get; set; }
        public string AssemblyPath { get; set; }
        public string Category { get; set; }
        public string UserInterface { get; set; }
        public string Version { get; set; }
    }

    public class TeklaPluginScanner
    {
        private static readonly List<string> ProbeDirectories = new List<string>();

        public static int Main(string[] args)
        {
            if (args.Length == 0)
            {
                Console.WriteLine("Usage: TeklaPluginScanner.exe <directory_or_dll> [output_json]");
                return 1;
            }

            string targetPath = args[0];
            string outputFile = args.Length > 1 ? args[1] : null;

            // Configure assembly resolve probe directories
            string targetDir = Directory.Exists(targetPath) ? targetPath : Path.GetDirectoryName(targetPath);
            if (!string.IsNullOrEmpty(targetDir)) ProbeDirectories.Add(targetDir);

            string envBin = Environment.GetEnvironmentVariable("TEKLA_BIN");
            if (!string.IsNullOrEmpty(envBin) && Directory.Exists(envBin)) ProbeDirectories.Add(envBin);

            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string teklaBase = Path.Combine(progFiles, "Tekla Structures");
            if (Directory.Exists(teklaBase))
            {
                foreach (string verDir in Directory.GetDirectories(teklaBase))
                {
                    string verBin = Path.Combine(verDir, "bin");
                    if (Directory.Exists(verBin)) ProbeDirectories.Add(verBin);
                }
            }

            string clientBin = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
            if (!string.IsNullOrEmpty(clientBin)) ProbeDirectories.Add(clientBin);

            AppDomain.CurrentDomain.AssemblyResolve += ResolveAssembly;

            var plugins = new List<PluginMetadata>();

            if (File.Exists(targetPath) && targetPath.EndsWith(".dll", StringComparison.OrdinalIgnoreCase))
            {
                ScanAssembly(targetPath, plugins);
            }
            else if (Directory.Exists(targetPath))
            {
                string[] dlls = Directory.GetFiles(targetPath, "*.dll", SearchOption.AllDirectories);
                foreach (string dll in dlls)
                {
                    ScanAssembly(dll, plugins);
                }
            }

            string json = SerializePluginsToJson(plugins);

            if (!string.IsNullOrEmpty(outputFile))
            {
                File.WriteAllText(outputFile, json, new UTF8Encoding(false));
                Console.WriteLine(string.Format("[TeklaPluginScanner] Found {0} plugins. Output saved to: {1}", plugins.Count, outputFile));
            }
            else
            {
                Console.WriteLine(json);
            }

            return 0;
        }

        private static Assembly ResolveAssembly(object sender, ResolveEventArgs args)
        {
            string simpleName = args.Name.Split(',')[0].Trim();
            foreach (string dir in ProbeDirectories)
            {
                string candidate = Path.Combine(dir, simpleName + ".dll");
                if (File.Exists(candidate))
                {
                    try
                    {
                        return Assembly.LoadFrom(candidate);
                    }
                    catch (Exception) { }
                }
            }
            return null;
        }

        private static void ScanAssembly(string dllPath, List<PluginMetadata> results)
        {
            try
            {
                byte[] bytes = File.ReadAllBytes(dllPath);
                Assembly asm = Assembly.Load(bytes);

                Type[] types;
                try
                {
                    types = asm.GetTypes();
                }
                catch (ReflectionTypeLoadException ex)
                {
                    types = ex.Types;
                }

                if (types == null) return;

                foreach (Type t in types)
                {
                    if (t == null || !t.IsClass || t.IsAbstract) continue;

                    string pluginName = null;
                    string uiName = null;
                    bool isPlugin = false;

                    // 1. Check custom attributes by name (matches [Plugin("...")] without hard runtime dependency)
                    try
                    {
                        object[] attrs = t.GetCustomAttributes(false);
                        foreach (object a in attrs)
                        {
                            string attrName = a.GetType().Name;
                            if (attrName.Equals("PluginAttribute", StringComparison.OrdinalIgnoreCase) ||
                                attrName.Equals("Plugin", StringComparison.OrdinalIgnoreCase))
                            {
                                isPlugin = true;
                                PropertyInfo pName = a.GetType().GetProperty("Name") ?? a.GetType().GetProperty("PluginName");
                                if (pName != null)
                                {
                                    object val = pName.GetValue(a, null);
                                    if (val != null) pluginName = val.ToString();
                                }
                            }
                            else if (attrName.Equals("PluginUserInterfaceAttribute", StringComparison.OrdinalIgnoreCase))
                            {
                                PropertyInfo pUi = a.GetType().GetProperty("UserInterface") ?? a.GetType().GetProperty("DialogName");
                                if (pUi != null)
                                {
                                    object val = pUi.GetValue(a, null);
                                    if (val != null) uiName = val.ToString();
                                }
                            }
                        }
                    }
                    catch (Exception) { }

                    // 2. Check base class or naming heuristic
                    if (!isPlugin)
                    {
                        Type baseType = t.BaseType;
                        while (baseType != null)
                        {
                            if (baseType.Name.Equals("PluginBase", StringComparison.OrdinalIgnoreCase) ||
                                baseType.Name.StartsWith("PluginBase`", StringComparison.OrdinalIgnoreCase))
                            {
                                isPlugin = true;
                                break;
                            }
                            baseType = baseType.BaseType;
                        }
                    }

                    if (isPlugin || (t.Name.EndsWith("Plugin", StringComparison.OrdinalIgnoreCase) && !t.Name.Contains("Worker") && !t.Name.Contains("Interface")))
                    {
                        string cat = "Modeling";
                        string ns = t.Namespace ?? "";
                        if (ns.Contains("Drawing") || dllPath.Contains("Drawing")) cat = "Drawing";
                        else if (ns.Contains("Concrete") || dllPath.Contains("Concrete")) cat = "Concrete";
                        else if (ns.Contains("Steel") || dllPath.Contains("Steel")) cat = "Steel";
                        else if (ns.Contains("Analysis") || dllPath.Contains("Analysis")) cat = "Analysis";

                        results.Add(new PluginMetadata
                        {
                            Name = !string.IsNullOrEmpty(pluginName) ? pluginName : t.Name,
                            ClassName = t.FullName,
                            AssemblyPath = dllPath,
                            Category = cat,
                            UserInterface = uiName ?? "",
                            Version = asm.GetName().Version != null ? asm.GetName().Version.ToString() : "1.0.0.0"
                        });
                    }
                }
            }
            catch (Exception) { }
        }

        private static string SerializePluginsToJson(List<PluginMetadata> plugins)
        {
            var sb = new StringBuilder();
            sb.Append("[\n");
            for (int i = 0; i < plugins.Count; i++)
            {
                var p = plugins[i];
                sb.Append("  {\n");
                sb.Append(string.Format("    \"name\": \"{0}\",\n", EscapeJson(p.Name)));
                sb.Append(string.Format("    \"class_name\": \"{0}\",\n", EscapeJson(p.ClassName)));
                sb.Append(string.Format("    \"assembly_path\": \"{0}\",\n", EscapeJson(p.AssemblyPath)));
                sb.Append(string.Format("    \"category\": \"{0}\",\n", EscapeJson(p.Category)));
                sb.Append(string.Format("    \"user_interface\": \"{0}\",\n", EscapeJson(p.UserInterface)));
                sb.Append(string.Format("    \"version\": \"{0}\"\n", EscapeJson(p.Version)));
                sb.Append(i == plugins.Count - 1 ? "  }\n" : "  },\n");
            }
            sb.Append("]");
            return sb.ToString();
        }

        private static string EscapeJson(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            return s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\n", "\\n").Replace("\r", "\\r");
        }
    }
}
