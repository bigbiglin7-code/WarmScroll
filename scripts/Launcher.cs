using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("WarmScroll")]
[assembly: AssemblyProduct("暖页 · 头控滚动")]
[assembly: AssemblyVersion("1.0.0.0")]
class WarmScrollLauncher {
    [STAThread]
    static int Main() {
        try {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string exe = Path.Combine(root, @"runtime\pythonw.exe");
            string entry = Path.Combine(root, @"app\start.py");
            if (!File.Exists(exe) || !File.Exists(entry)) {
                throw new FileNotFoundException("请先完整解压 WarmScroll 压缩包，再双击文件夹内的 WarmScroll.exe。");
            }
            var info = new ProcessStartInfo(exe, "-B \""+entry+"\"");
            info.WorkingDirectory = root;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            using (var p = Process.Start(info)) {
                if (p.WaitForExit(1500) && p.ExitCode != 0) {
                    throw new Exception("暖页未能启动，请完整解压到可写文件夹。需要 Windows 10 或 11 的 x64 系统。");
                }
            }
            return 0;
        } catch (Exception err) {
            MessageBox.Show(err.Message, "暖页", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
