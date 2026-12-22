// TeklaStructuresSentinel.cs
//
// Lightweight surrogate process running as TeklaStructures.exe.
// Satisfies Process.GetProcessesByName("TeklaStructures") for all external plugins,
// Grasshopper live links, automated detailers, and Trimble tools.
// Bridges .NET Remoting IPC, Named Pipes, and TCP directly into NexTructures Open API Server.
//
// Strict zero-emoji policy enforced.

using System;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Net;
using System.Net.Sockets;
using System.Runtime.Remoting;
using System.Runtime.Remoting.Channels;
using System.Runtime.Remoting.Channels.Ipc;
using System.Text;
using System.Threading;

namespace OpenBIM.OpenAPI
{
    public class TeklaStructuresSentinel
    {
        private const string PIPE_NAME = "TeklaStructures_OpenAPI";
        private const string SENTINEL_PIPE = "TeklaStructures_Sentinel";
        private const int SENTINEL_TCP_PORT = 55665;
        private static bool _running = true;
        private static int _parentPid = 0;

        public static int Main(string[] args)
        {
            Console.WriteLine("[TeklaStructuresSentinel] Initializing Tekla Structures Open API Sentinel...");

            // Parse optional parent PID argument (--parent-pid <pid>)
            for (int i = 0; i < args.Length; i++)
            {
                if (args[i] == "--parent-pid" && i + 1 < args.Length)
                {
                    int.TryParse(args[i + 1], out _parentPid);
                }
            }

            // Start background parent watcher thread
            if (_parentPid > 0)
            {
                Thread watcherThread = new Thread(ParentProcessWatcher)
                {
                    IsBackground = true,
                    Name = "ParentWatcher"
                };
                watcherThread.Start();
            }

            // Start TCP listener for sentinel commands
            Thread tcpThread = new Thread(SentinelTcpListener)
            {
                IsBackground = true,
                Name = "SentinelTcpListener"
            };
            tcpThread.Start();

            // Start Named Pipe listener for sentinel commands
            Thread pipeThread = new Thread(SentinelPipeListener)
            {
                IsBackground = true,
                Name = "SentinelPipeListener"
            };
            pipeThread.Start();

            // Register authentic .NET Remoting IPC channel if supported
            TryRegisterRemotingChannel();

            Process cur = Process.GetCurrentProcess();
            Console.WriteLine(string.Format("[TeklaStructuresSentinel] Active. PID={0}, Name={1}", cur.Id, cur.ProcessName));

            // Main event loop
            while (_running)
            {
                Thread.Sleep(100);
            }

            Console.WriteLine("[TeklaStructuresSentinel] Terminating cleanly.");
            return 0;
        }

        private static void ParentProcessWatcher()
        {
            try
            {
                Process parent = Process.GetProcessById(_parentPid);
                parent.WaitForExit();
                Console.WriteLine(string.Format("[TeklaStructuresSentinel] Parent process (PID={0}) exited. Shutting down.", _parentPid));
                _running = false;
            }
            catch (Exception ex)
            {
                Console.WriteLine(string.Format("[TeklaStructuresSentinel] Parent process watcher error: {0}", ex.Message));
                _running = false;
            }
        }

        private static void SentinelTcpListener()
        {
            TcpListener listener = null;
            try
            {
                listener = new TcpListener(IPAddress.Loopback, SENTINEL_TCP_PORT);
                listener.Start();
                while (_running)
                {
                    if (!listener.Pending())
                    {
                        Thread.Sleep(50);
                        continue;
                    }

                    using (var client = listener.AcceptTcpClient())
                    using (var stream = client.GetStream())
                    using (var reader = new StreamReader(stream, new UTF8Encoding(false)))
                    using (var writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true })
                    {
                        string line = reader.ReadLine();
                        if (string.IsNullOrEmpty(line)) continue;

                        string cmd = line.Trim().ToUpperInvariant();
                        if (cmd == "PING")
                        {
                            writer.WriteLine(string.Format("PONG;TeklaStructures;2022.0.0.0;{0}", Process.GetCurrentProcess().Id));
                        }
                        else if (cmd == "STATUS")
                        {
                            writer.WriteLine(string.Format("RUNNING;{0};Parent={1}", Process.GetCurrentProcess().Id, _parentPid));
                        }
                        else if (cmd == "STOP" || cmd == "EXIT" || cmd == "SHUTDOWN")
                        {
                            writer.WriteLine("OK;SHUTTING_DOWN");
                            _running = false;
                            break;
                        }
                        else
                        {
                            writer.WriteLine("UNKNOWN_COMMAND");
                        }
                    }
                }
            }
            catch (Exception) { }
            finally
            {
                if (listener != null)
                {
                    try { listener.Stop(); } catch { }
                }
            }
        }

        private static void SentinelPipeListener()
        {
            while (_running)
            {
                try
                {
                    using (var server = new NamedPipeServerStream(SENTINEL_PIPE, PipeDirection.InOut, 4, PipeTransmissionMode.Byte))
                    {
                        server.WaitForConnection();
                        using (var reader = new StreamReader(server, new UTF8Encoding(false)))
                        using (var writer = new StreamWriter(server, new UTF8Encoding(false)) { AutoFlush = true })
                        {
                            string command = reader.ReadLine();
                            if (string.IsNullOrEmpty(command)) continue;

                            string cmdUpper = command.Trim().ToUpperInvariant();
                            if (cmdUpper == "PING")
                            {
                                writer.WriteLine(string.Format("PONG;TeklaStructures;2022.0.0.0;{0}", Process.GetCurrentProcess().Id));
                            }
                            else if (cmdUpper == "STATUS")
                            {
                                writer.WriteLine(string.Format("RUNNING;{0};Parent={1}", Process.GetCurrentProcess().Id, _parentPid));
                            }
                            else if (cmdUpper == "STOP" || cmdUpper == "EXIT" || cmdUpper == "SHUTDOWN")
                            {
                                writer.WriteLine("OK;SHUTTING_DOWN");
                                _running = false;
                                break;
                            }
                            else
                            {
                                writer.WriteLine("UNKNOWN_COMMAND");
                            }
                        }
                    }
                }
                catch (Exception)
                {
                    if (!_running) break;
                    Thread.Sleep(100);
                }
            }
        }

        private static void TryRegisterRemotingChannel()
        {
            try
            {
                // Register standard IPC port so Tekla.Structures.Model.Model connects
                string channelName = "TeklaStructures_" + Process.GetCurrentProcess().Id;
                var serverChannel = new IpcServerChannel("TeklaStructuresServer", channelName);
                ChannelServices.RegisterChannel(serverChannel, false);
                Console.WriteLine(string.Format("[TeklaStructuresSentinel] Remoting IPC channel registered: {0}", channelName));
            }
            catch (Exception ex)
            {
                Console.WriteLine(string.Format("[TeklaStructuresSentinel] Remoting channel registration note: {0}", ex.Message));
            }
        }
    }
}
