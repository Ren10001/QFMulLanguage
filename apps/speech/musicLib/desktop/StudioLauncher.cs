using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal static class StudioLauncher {
    static readonly JavaScriptSerializer Json = new JavaScriptSerializer();
    static bool Ready(int port) {
        try {
            var request=(HttpWebRequest)WebRequest.Create("http://127.0.0.1:"+port+"/studio/version");
            request.Proxy=null;request.Timeout=2000;
            using(var response=request.GetResponse()) using(var reader=new StreamReader(response.GetResponseStream()))
                return reader.ReadToEnd().Contains("version");
        } catch { return false; }
    }
    [STAThread] static int Main(string[] args) {
        try {
            string directory=AppDomain.CurrentDomain.BaseDirectory;
            var config=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(directory,"app-config.json"),Encoding.UTF8));
            string root=Convert.ToString(config["project_root"]), python=Convert.ToString(config["python"]);
            int port=Convert.ToInt32(config["port"]);
            if(args.Length>0 && args[0]=="--check") {
                string result=Json.Serialize(new {project_exists=File.Exists(Path.Combine(root,"webui.py")),python_exists=File.Exists(python),service_ready=Ready(port),port=port});
                File.WriteAllText(Path.Combine(directory,"启动检查.json"),result,Encoding.UTF8);
                return File.Exists(Path.Combine(root,"webui.py")) && File.Exists(python)?0:1;
            }
            if(!File.Exists(Path.Combine(root,"webui.py")) || !File.Exists(python)) throw new Exception("找不到工作台或 Python，请检查 app-config.json 中的实际安装目录。");
            if(!Ready(port)) {
                var process=new ProcessStartInfo(python,"-B -u webui.py --port "+port);
                process.WorkingDirectory=root;process.UseShellExecute=false;process.CreateNoWindow=true;
                process.EnvironmentVariables["PYTHONUTF8"]="1";
                process.EnvironmentVariables["GRADIO_ANALYTICS_ENABLED"]="False";
                process.EnvironmentVariables["NO_PROXY"]="127.0.0.1,localhost";
                Process.Start(process);
                bool ready=false;
                for(int i=0;i<90;i++) { if(Ready(port)) {ready=true;break;} Thread.Sleep(1000); }
                if(!ready) throw new Exception("工作台未能启动。请运行项目中的启动语音库.cmd 查看详细错误。");
            }
            string url="http://127.0.0.1:"+port+"/";
            string edge=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Microsoft","Edge","Application","msedge.exe");
            string chrome=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"Google","Chrome","Application","chrome.exe");
            string browser=File.Exists(edge)?edge:File.Exists(chrome)?chrome:null;
            if(browser!=null) {
                string profile=Path.Combine(root,"runtime","desktop-app-profile");
                Process.Start(new ProcessStartInfo(browser,"--app="+url+" --user-data-dir=\""+profile+"\" --no-first-run") {UseShellExecute=false});
            } else Process.Start(new ProcessStartInfo(url) {UseShellExecute=true});
            return 0;
        } catch(Exception error) { MessageBox.Show(error.Message,"粤语配音工作台",MessageBoxButtons.OK,MessageBoxIcon.Error); return 1; }
    }
}
