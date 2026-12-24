﻿using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Drawing;
using System.Reflection;
using System.Windows.Forms;
using System.Threading;
using System.Linq;
using System.Text;

[assembly: AssemblyCompany("Team BABEL")]
[assembly: AssemblyInformationalVersion("2.2.1")]
[assembly: AssemblyTitle("BABEL Prompt Maker 2.2.1 Update")]
[assembly: AssemblyProduct("BABEL Prompt Maker")]
[assembly: AssemblyVersion("2.2.1.0")]
[assembly: AssemblyFileVersion("2.2.1.0")]

static class Program {
 [STAThread] static int Main(string[] args) { Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
#if TEST
 if(args.Length==3 && args[0]=="--qa-scale"){var form=new Installer();float factor=Single.Parse(args[1],System.Globalization.CultureInfo.InvariantCulture);form.Scale(new SizeF(factor,factor));form.QaCapture("initial",args[2]);Application.Run(form);return 0;}
 if(args.Length==4 && args[0]=="--qa-live"){var form=new Installer();form.QaLive(args[1],args[2],args[3]=="cancel");Application.Run(form);return 0;}
 if(args.Length==2 && args[0]=="--qa-dialog"){BrandDialog.CaptureForTest(args[1]);return 0;}
 if(args.Length==3 && args[0]=="--qa-capture"){var form=new Installer();form.QaCapture(args[1],args[2]);Application.Run(form);return 0;}
 if(args.Length==1 && args[0]=="--verify-options"){using(var form=new Installer())return form.VerifyOptions()?0:1;}
 if(args.Length==1 && args[0]=="--qa-completion"){var form=new Installer();form.ShowCompletionForTest();Application.Run(form);return 0;}
 if(args.Length==2 && (args[0]=="--verify" || args[0]=="--verify-and-delete")){try { using(var form=new Installer()){form.Verify(args[1]);if(args[0]=="--verify-and-delete")form.FinishForTest();}return 0;} catch(Exception){return 1;}}
#endif
 if(args.Length==2 && args[0]=="--capture-initial"){var form=new Installer();form.CaptureInitial(args[1]);Application.Run(form);return 0;}
 var installer=new Installer();if(args.Length==2 && args[0]=="--path")installer.SetTarget(args[1]);Application.Run(installer);return 0; }
}
sealed class Installer : Form {
 [System.Runtime.InteropServices.DllImport("dwmapi.dll",PreserveSig=true)] static extern int DwmSetWindowAttribute(IntPtr hwnd,int attribute,ref int value,int size);
 protected override void OnHandleCreated(EventArgs e){base.OnHandleCreated(e);try{int dark=1;DwmSetWindowAttribute(Handle,20,ref dark,sizeof(int));}catch(DllNotFoundException){}catch(EntryPointNotFoundException){}}
#if UPDATE
 const bool UpdateMode=true;
#else
 const bool UpdateMode=false;
#endif
 readonly Color bg=Color.FromArgb(19,17,34), box=Color.FromArgb(30,26,48), accent=Color.FromArgb(94,40,192);
 TextBox target; Button action,cancel,browse,notes; Label status,step,stage2,stage3,optionsTitle,mainTitle; BrandProgress progress; CheckBox shortcut,manual,launch,remove,viewPatch,openFolder; string temp,patchDir,cancelFile; bool running,complete; volatile bool cancelled;
 public Installer() {
  Icon=Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
  Text=UpdateMode?"BABEL Prompt Maker 2.2.1 업데이트":"BABEL 설치"; ClientSize=new Size(1100,740); MinimumSize=new Size(1100,740); StartPosition=FormStartPosition.CenterScreen; BackColor=bg; ForeColor=Color.White; Font=new Font("Malgun Gothic",10); AutoScaleMode=AutoScaleMode.Dpi; MaximizeBox=false; FormBorderStyle=FormBorderStyle.FixedSingle;
  var left=new BrandSidebar {Location=new Point(0,0),Size=new Size(275,740),Dock=DockStyle.Left,BackColor=Color.FromArgb(25,19,44)};Controls.Add(left);
  using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("ci.png")){using(var image=Image.FromStream(stream)){left.Controls.Add(new PictureBox {Image=new Bitmap(image),BackColor=Color.Transparent,SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(22,450),Size=new Size(230,230)});}}
  Place(left,Label("BABEL Prompt Maker",13,true),28,35);Place(left,Label(UpdateMode?"2.2.1 Update":"포터블 버전  RC 0.8.4",11,false),28,70);
  step=Step(UpdateMode?"①  업데이트 확인":"①  설치 확인",125);stage2=Step(UpdateMode?"②  업데이트 적용":"②  압축 해제",175);stage3=Step("③  완료",225);left.Controls.Add(step);left.Controls.Add(stage2);left.Controls.Add(stage3);step.BackColor=accent;
  var right=new Panel {Dock=DockStyle.Fill,BackColor=bg,AutoScroll=true};Controls.Add(right);right.BringToFront();right.Paint+=(sender,e)=>{e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;using(var shadow=new SolidBrush(Color.FromArgb(85,4,2,12))){using(var shape=RoundPanel.PathFor(new Rectangle(31,(int)((UpdateMode?178:160)*0.85f)+5,655,146),16))e.Graphics.FillPath(shadow,shape);}};
  mainTitle=Label(UpdateMode?"프로그램 업데이트":"포터블 프로그램 설치",23,true);Place(right,mainTitle,32,24);
  using(var payload=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))using(var archive=new ZipArchive(payload,ZipArchiveMode.Read)){
   int count=archive.Entries.Count(x=>!String.IsNullOrEmpty(x.Name) && (!UpdateMode || (x.FullName!="Apply-RC084.ps1" && x.FullName!="PATCH_MANIFEST.json" && x.FullName!="PATCH_APPLY_KO.txt")));
   if(UpdateMode){CardText(right,"현재 버전\n2.2.0 / 2.2.1",32,88,180,66,false);var arrow=new Panel {Size=new Size(42,66),BackColor=bg};arrow.Paint+=(sender,e)=>TextRenderer.DrawText(e.Graphics,"→",new Font("Malgun Gothic",18,FontStyle.Bold),arrow.ClientRectangle,Color.White,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPadding);Place(right,arrow,220,88);CardText(right,"업데이트 버전\n2.2.1",270,88,190,66,true);CardText(right,String.Format("업데이트 용량  {0:N1} MB\n적용 파일  {1}개",payload.Length/1048576.0,count),480,88,270,66,false);}
   else CardText(right,String.Format("압축 크기  {0:N1} MB     ·     파일  {1}개",payload.Length/1048576.0,count),32,90,350,48,false);
  }
  var card=new RoundPanel {Location=new Point(32,UpdateMode?178:160),Size=new Size(750,172),Fill=Color.FromArgb(37,28,62),Stroke=Color.FromArgb(105,58,163),Radius=16};right.Controls.Add(card);
  Place(card,Label(UpdateMode?"✦  주요 변경사항":"✦  주요 기능",15,true),20,12);
  var divider=new Panel {Location=new Point(22,48),Size=new Size(705,1),BackColor=Color.FromArgb(91,56,139)};card.Controls.Add(divider);
  if(UpdateMode){Feature(card,"✓","보관함 전환 위치 개선",25,58);Feature(card,"✓","트리거 적용 동기화",25,110);Feature(card,"✓","트리거 팝업 정렬 개선",380,58);Feature(card,"✓","설치기 표시 개선",380,110);}
  else {Feature(card,"▧","AI 이미지·영상·오디오\n프롬프트 생성",24,60);Feature(card,"文","한국어 입력을 영문 프롬프트로 변환",24,112);Feature(card,"▱","로컬 AI 기반 오프라인 처리",390,60);Feature(card,"◇","프롬프트 보관함 및 모델별 설정 관리",390,112);}

  int top=UpdateMode?365:347;notes=MakeButton(UpdateMode?"전체 변경사항 보기  ↗":"빠른 시작 가이드  ↗",220);notes.Location=new Point(32,top);notes.Click+=(s,e)=>{if(UpdateMode)OpenNotes();else OpenGuide();};right.Controls.Add(notes);
  Place(right,Label(UpdateMode?"기존 BABEL 설치 폴더":"설치할 새 BABEL 폴더",11,true),32,top+64);
  var pathBox=new RoundPanel {Location=new Point(32,top+94),Size=new Size(594,42),Fill=Color.FromArgb(35,29,52),Stroke=Color.FromArgb(100,88,126),Radius=10};right.Controls.Add(pathBox);
  target=new TextBox {Location=new Point(13,10),Width=566,Text=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),"BABEL"),BackColor=Color.FromArgb(35,29,52),ForeColor=Color.White,BorderStyle=BorderStyle.None,Font=new Font("Malgun Gothic",11)};pathBox.Controls.Add(target);
  browse=MakeButton("찾아보기",140);((RoundButton)browse).Secondary=true;browse.Location=new Point(642,top+94);browse.Click+=(s,e)=>{using(var d=new FolderBrowserDialog()){d.Description=UpdateMode?"기존 BABEL 설치 폴더를 선택하세요.":"설치할 폴더를 선택하세요.";if(d.ShowDialog()==DialogResult.OK)target.Text=d.SelectedPath;}};right.Controls.Add(browse);
  progress=new BrandProgress {Location=new Point(32,top+157),Width=750,Height=12,Style=ProgressBarStyle.Continuous};right.Controls.Add(progress);status=Label("준비됨",10,false);Place(right,status,32,top+177);
  shortcut=new RoundCheck {Text="바탕화면 바로가기 만들기",Checked=true,AutoSize=true,Visible=false};manual=new CheckBox {Text="사용설명서 읽기 (문서 없음)",Checked=false,AutoSize=true,Enabled=false,Visible=false};openFolder=new RoundCheck {Text="설치 폴더 열기",AutoSize=true,Visible=false};launch=new RoundCheck {Text="BABEL 실행",AutoSize=true,Visible=false};remove=new RoundCheck {Text="설치 파일을 휴지통으로 이동",AutoSize=true,Visible=false};viewPatch=new RoundCheck {Text="업데이트 패치 보기",AutoSize=true,Visible=false};optionsTitle=Label("완료 옵션",11,true);optionsTitle.Visible=false;Place(right,optionsTitle,32,top+201);int cy=top+230;foreach(var c in new[]{shortcut,openFolder,viewPatch,launch,remove}){c.Location=new Point(32,cy);cy+=25;right.Controls.Add(c);}
  action=MakeButton(UpdateMode?"업데이트":"설치",210);action.Location=new Point(572,top+246);cancel=MakeButton("취소",130);((RoundButton)cancel).Secondary=true;cancel.Location=new Point(430,top+246);action.Click+=(s,e)=>Action();cancel.Click+=(s,e)=>{if(!running){Close();return;}try{cancelled=true;File.WriteAllText(cancelFile,"cancel");cancel.Enabled=false;status.Text="취소 및 복구 중입니다...";}catch(Exception ex){cancelled=false;BrandDialog.Show("취소 신호를 기록할 수 없습니다: "+ex.Message);}};right.Controls.Add(action);right.Controls.Add(cancel);
  MinimumSize=Size.Empty;Scale(new SizeF(0.8727f,0.85f));MinimumSize=Size;
  FormClosing+=(s,e)=>{if(running){e.Cancel=true;status.Text="파일을 적용 중입니다. 완료될 때까지 기다려 주세요.";}else Cleanup();};
 }
 void Feature(Control parent,string symbol,string text,int x,int y){var tile=new RoundPanel {Location=new Point(x,y),Size=new Size(36,34),Fill=Color.FromArgb(67,42,104),Stroke=Color.FromArgb(67,42,104),Radius=9};parent.Controls.Add(tile);var mark=Label(symbol,14,true);mark.ForeColor=Color.FromArgb(196,130,255);mark.AutoSize=false;mark.Dock=DockStyle.Fill;mark.TextAlign=ContentAlignment.MiddleCenter;tile.Controls.Add(mark);Place(parent,Label(text,10,false),x+48,y+3);}
 void Place(Control parent,Control child,int x,int y){child.Location=new Point(x,y);parent.Controls.Add(child);}
 Label Step(string text,int y){var l=new StepLabel {Text=text,Font=new Font("Malgun Gothic",12,FontStyle.Bold),ForeColor=Color.White,BackColor=Color.Transparent};l.AutoSize=false;l.Size=new Size(240,42);l.Location=new Point(20,y);l.TextAlign=ContentAlignment.MiddleLeft;l.Padding=new Padding(10,0,0,0);return l;}
 void CardText(Control parent,string text,int x,int y,int w,int h,bool selected){var panel=new RoundPanel {Location=new Point(x,y),Size=new Size(w,h),Fill=selected?Color.FromArgb(57,36,91):Color.FromArgb(35,29,52),Stroke=selected?Color.FromArgb(156,76,244):Color.FromArgb(88,77,111),Radius=14};parent.Controls.Add(panel);var l=Label(text,10,true);l.AutoSize=false;l.Dock=DockStyle.Fill;l.TextAlign=ContentAlignment.MiddleCenter;panel.Controls.Add(l);}
 Label Label(string t,float size,bool bold){return new Label {Text=t,AutoSize=true,MaximumSize=new Size(700,0),Font=new Font("Malgun Gothic",size,bold?FontStyle.Bold:FontStyle.Regular),ForeColor=Color.White,BackColor=Color.Transparent,Margin=new Padding(0,2,0,2)};}
 Button MakeButton(string t,int width){return new RoundButton {Text=t,Width=width,Height=42,Font=new Font("Malgun Gothic",10,FontStyle.Bold),ForeColor=Color.White};}
 public void CaptureInitial(string path){Shown+=(sender,e)=>{Activate();var timer=new System.Windows.Forms.Timer{Interval=500};timer.Tick+=(s,ev)=>{timer.Stop();timer.Dispose();using(var bmp=new Bitmap(Width,Height)){using(var g=Graphics.FromImage(bmp))g.CopyFromScreen(Location,Point.Empty,Size);bmp.Save(path,System.Drawing.Imaging.ImageFormat.Png);}Close();};timer.Start();};}
 public void SetTarget(string path){target.Text=path;}
 string ExtractResource(string name,string dest){using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(name))using(var f=File.Create(dest))s.CopyTo(f);return dest;}
 string EnsureTemp(){if(temp==null){temp=Path.Combine(Path.GetTempPath(),"BABEL_RC084_"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(temp);}return temp;}
 void OpenPdf(string file){try{if(!File.Exists(file))throw new FileNotFoundException("릴리즈 노트 파일이 없습니다.",file);string prog=Convert.ToString(Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.pdf\UserChoice","ProgId",""));string cmd=String.IsNullOrEmpty(prog)?"":Convert.ToString(Microsoft.Win32.Registry.GetValue(@"HKEY_CLASSES_ROOT\"+prog+@"\shell\open\command","", ""));bool broken=false;if(!String.IsNullOrEmpty(cmd)&&cmd.StartsWith("\"")){int end=cmd.IndexOf("\"",1);if(end>1)broken=!File.Exists(Environment.ExpandEnvironmentVariables(cmd.Substring(1,end-1)));}if(broken){string edge=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"Microsoft\Edge\Application\msedge.exe");if(!File.Exists(edge))throw new FileNotFoundException("기본 PDF 연결 프로그램을 찾을 수 없습니다.");Process.Start(new ProcessStartInfo(edge,"\""+file+"\""){UseShellExecute=true});}else Process.Start(new ProcessStartInfo(file){UseShellExecute=true});}catch(Exception ex){BrandDialog.Show("PDF를 열 수 없습니다. 파일과 기본 PDF 연결 프로그램을 확인하세요.\n"+file+"\n"+ex.Message,"릴리즈 노트",MessageBoxButtons.OK,MessageBoxIcon.Warning);}}
 void OpenNotes(){try{string file=Path.Combine(EnsureTemp(),"BABEL_221_RELEASE_NOTES.pdf");if(!File.Exists(file))ExtractResource("notes.pdf",file);OpenPdf(file);}catch(Exception ex){BrandDialog.Show("릴리즈 노트를 준비할 수 없습니다.\n"+ex.Message,"릴리즈 노트",MessageBoxButtons.OK,MessageBoxIcon.Warning);}}
 void OpenGuide(){try{string path=Path.Combine(EnsureTemp(),"BABEL_빠른_시작.txt");using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){var entry=zip.Entries.FirstOrDefault(x=>x.FullName.EndsWith("/README.txt",StringComparison.OrdinalIgnoreCase));if(entry==null)throw new FileNotFoundException("빠른 시작 안내를 찾을 수 없습니다.");using(var input=entry.Open())using(var output=File.Create(path))input.CopyTo(output);}Process.Start(new ProcessStartInfo(path){UseShellExecute=true});}catch(Exception ex){BrandDialog.Show("빠른 시작 안내를 열 수 없습니다.\n"+ex.Message,"빠른 시작",MessageBoxButtons.OK,MessageBoxIcon.Warning);}}
 void Action(){if(complete){Finish();return;}string path;try{path=Path.GetFullPath(target.Text);if(UpdateMode){if(!File.Exists(Path.Combine(path,"BPM.exe")))throw new Exception("지원되는 BABEL BPM.exe가 있는 폴더를 선택하세요.");if(Process.GetProcessesByName("BPM").Length>0)throw new Exception("실행 중인 BABEL을 종료하세요.");} else if(Directory.Exists(path)&&Directory.EnumerateFileSystemEntries(path).Any())throw new Exception("비어 있는 새 폴더를 선택하세요.");}catch(Exception ex){BrandDialog.Show(ex.Message);return;}
  try{cancelFile=Path.Combine(EnsureTemp(),"cancel");if(File.Exists(cancelFile))File.Delete(cancelFile);}catch(Exception ex){BrandDialog.Show(ex.Message);return;}cancelled=false;running=true;action.Enabled=false;cancel.Enabled=true;browse.Enabled=false;target.Enabled=false;progress.Style=ProgressBarStyle.Marquee;step.BackColor=Color.Transparent;stage2.BackColor=accent;status.Text="파일을 확인하고 적용하고 있습니다...";ThreadPool.QueueUserWorkItem(_=>{string error=null;bool access=false;try{if(UpdateMode)ApplyPatch(path);else ExtractPortable(path);}catch(Exception ex){error=ex.Message;access=ex is UnauthorizedAccessException;}BeginInvoke((MethodInvoker)(()=>Done(error,access)));});
 }
 void SetProgress(int done,int total){if(!IsHandleCreated||total<=0)return;BeginInvoke((MethodInvoker)(()=>{progress.Style=ProgressBarStyle.Continuous;progress.Maximum=total;progress.Value=Math.Min(done,total);status.Text=String.Format("완료 파일 {0} / {1}",done,total);
#if TEST
 if(qaDir!=null&&!qaCaptured){qaCaptured=true;QaSave("progress");if(qaCancel)cancel.PerformClick();}
#endif
 }));}
 void ExtractZip(string resource,string destination,bool stripRoot){using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(resource))using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){int total=zip.Entries.Count(x=>!String.IsNullOrEmpty(x.Name));int done=0;foreach(var entry in zip.Entries){if(cancelled)throw new OperationCanceledException("사용자가 취소했습니다.");string name=entry.FullName;if(stripRoot){int i=name.IndexOf('/');if(i<0)continue;name=name.Substring(i+1);}if(String.IsNullOrEmpty(name))continue;string full=Path.GetFullPath(Path.Combine(destination,name.Replace('/',Path.DirectorySeparatorChar)));if(!full.StartsWith(destination+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new Exception("잘못된 압축 경로입니다.");if(String.IsNullOrEmpty(entry.Name)){Directory.CreateDirectory(full);continue;}Directory.CreateDirectory(Path.GetDirectoryName(full));using(var src=entry.Open())using(var dst=File.Create(full))src.CopyTo(dst);if(stripRoot)SetProgress(++done,total);}}}
#if TEST
 string qaDir;bool qaCancel,qaCaptured;
 void QaSave(string name){Refresh();using(var bmp=new Bitmap(Width,Height)){DrawToBitmap(bmp,new Rectangle(0,0,Width,Height));bmp.Save(Path.Combine(qaDir,name+".png"),System.Drawing.Imaging.ImageFormat.Png);}}
 public void QaLive(string targetPath,string directory,bool cancelDuringRun){qaDir=directory;qaCancel=cancelDuringRun;SetTarget(targetPath);Shown+=(s,e)=>{QaSave("initial");Action();if(qaCancel && UpdateMode){QaSave("progress");qaCaptured=true;cancel.PerformClick();}};}
 public void QaCapture(string state,string path){Shown+=(sender,e)=>{if(state=="progress"){step.BackColor=Color.Transparent;stage2.BackColor=accent;progress.Value=45;status.Text="완료 파일 45 / 100";action.Enabled=false;browse.Enabled=false;target.Enabled=false;}else if(state=="complete"){step.BackColor=Color.Transparent;Done(null,false);}else if(state=="cancel"){cancelled=true;Done("cancelled",false);}else if(state=="error"){status.Text="작업 실패";}Refresh();using(var bmp=new Bitmap(Width,Height)){DrawToBitmap(bmp,new Rectangle(0,0,Width,Height));bmp.Save(path,System.Drawing.Imaging.ImageFormat.Png);}Close();};}
 public void ShowCompletionForTest(){Done(null,false);}
 public bool VerifyOptions(){Done(null,false);return shortcut.Checked && !manual.Checked && !manual.Enabled && !launch.Checked && !remove.Checked && !viewPatch.Checked && action.Text=="완료";}
 public void FinishForTest(){complete=true;remove.Checked=true;Finish();}
 public void Verify(string path){cancelFile=Path.Combine(EnsureTemp(),"cancel");if(UpdateMode)ApplyPatch(Path.GetFullPath(path));else ExtractPortable(Path.GetFullPath(path));}
#endif
 void ExtractPortable(string path){string parent=Path.GetDirectoryName(path);if(String.IsNullOrEmpty(parent)||!Directory.Exists(parent))throw new Exception("상위 폴더가 없습니다.");string staging=Path.Combine(parent,".babel-stage-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(staging);try{ExtractZip("payload.zip",staging,true);if(cancelled)throw new OperationCanceledException("사용자가 취소했습니다.");if(Directory.Exists(path))Directory.Delete(path);Directory.Move(staging,path);}finally{if(Directory.Exists(staging))Directory.Delete(staging,true);}}
 void ApplyPatch(string path){
  patchDir=Path.Combine(EnsureTemp(),"patch");Directory.CreateDirectory(patchDir);
  string archive=ExtractResource("payload.zip",Path.Combine(patchDir,"payload.zip"));
  string helper=ExtractResource("helper.exe",Path.Combine(patchDir,"BabelUpdateHelper.exe"));
  var info=new ProcessStartInfo(helper,"\""+path.TrimEnd('\\')+"\" \""+archive+"\" \""+cancelFile+"\"");
  info.UseShellExecute=false;info.CreateNoWindow=true;info.RedirectStandardOutput=true;info.RedirectStandardError=true;info.StandardOutputEncoding=Encoding.UTF8;info.StandardErrorEncoding=Encoding.UTF8;
  using(var process=new Process()){process.StartInfo=info;var errors=new StringBuilder();process.ErrorDataReceived+=(sender,e)=>{if(e.Data!=null)errors.AppendLine(e.Data);};process.Start();process.BeginErrorReadLine();string line;
   while((line=process.StandardOutput.ReadLine())!=null){
    if(line.StartsWith("BABEL_ERROR:"))errors.AppendLine(line.Substring(12));
    if(line.StartsWith("BABEL_STATUS:")){var parts=line.Split(':');string stage=parts.Length>1?parts[1]:"";int n=0,total=0;if(parts.Length>3){Int32.TryParse(parts[2],out n);Int32.TryParse(parts[3],out total);}ReportStage(stage,n,total);}
   }
   process.WaitForExit();if(process.ExitCode!=0)throw new Exception("업데이트 실패 또는 취소. " + errors.ToString());
  }
 }
 void ReportStage(string stage,int done,int total){
  string message=stage=="CHECK"?"업데이트 대상 확인":stage=="BACKUP"?"기존 파일 백업":stage=="APPLY"?"업데이트 적용":stage=="VERIFY"?"무결성 검증":stage=="ROLLBACK"?"실패: 기존 파일 복구 중":stage=="DONE"?"업데이트 완료":"처리 중";
  if(!IsHandleCreated)return;BeginInvoke((MethodInvoker)(()=>{if(stage=="CHECK"){step.BackColor=accent;stage2.BackColor=Color.Transparent;}else if(stage=="BACKUP"||stage=="APPLY"||stage=="VERIFY"||stage=="ROLLBACK"){step.BackColor=Color.Transparent;stage2.BackColor=accent;}if(total>0){progress.Style=ProgressBarStyle.Continuous;progress.Maximum=total;progress.Value=Math.Min(done,total);}status.Text=message+(total>0?String.Format("  {0} / {1}",done,total):"");}));
 }
 void Done(string error,bool access){running=false;progress.Style=ProgressBarStyle.Continuous;if(error!=null){status.Text=cancelled?"취소됨":"작업 실패";
stage2.BackColor=Color.Transparent;step.BackColor=accent;action.Enabled=true;cancel.Enabled=true;browse.Enabled=true;target.Enabled=true;
#if TEST
 if(qaDir!=null && cancelled){QaSave("cancel");BeginInvoke((MethodInvoker)(()=>Close()));}
#endif
 if(!cancelled){if(access && BrandDialog.Show("선택한 폴더에 쓰기 권한이 없습니다. 관리자 권한으로 다시 실행하시겠습니까?", "권한 필요",MessageBoxButtons.YesNo,MessageBoxIcon.Question)==DialogResult.Yes){try{var elevated=new ProcessStartInfo(Assembly.GetExecutingAssembly().Location,"--path \""+target.Text+"\""){UseShellExecute=true,Verb="runas"};Process.Start(elevated);Close();return;}catch(Exception ex){BrandDialog.Show(ex.Message,"관리자 권한 실행 실패");}}else if(!access)BrandDialog.Show(error,"BABEL",MessageBoxButtons.OK,MessageBoxIcon.Error);}return;}complete=true;progress.Maximum=100;progress.Value=100;stage2.BackColor=Color.Transparent;stage3.BackColor=accent;status.Text=UpdateMode?"업데이트 완료: 2.2.1":"완료되었습니다.";if(UpdateMode)mainTitle.Text="업데이트 완료";optionsTitle.Visible=true;shortcut.Visible=!UpdateMode;openFolder.Visible=true;viewPatch.Visible=false;launch.Visible=true;remove.Visible=true;int optionY=optionsTitle.Bottom+7;foreach(var option in new[]{shortcut,openFolder,viewPatch,launch,remove})if(option.Visible){option.Top=optionY;optionY+=25;}action.Text=UpdateMode?"마침":"완료";action.Enabled=true;cancel.Visible=false;
#if TEST
 if(qaDir!=null){QaSave("complete");BeginInvoke((MethodInvoker)(()=>Close()));}
#endif
 }
 void Finish(){try{if(shortcut.Visible&&shortcut.Checked){Type t=Type.GetTypeFromProgID("WScript.Shell");dynamic shell=Activator.CreateInstance(t);dynamic link=shell.CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"BABEL Prompt Maker.lnk"));link.TargetPath=Path.Combine(target.Text,"BPM.exe");link.WorkingDirectory=target.Text;link.Save();}if(openFolder.Visible&&openFolder.Checked)Process.Start(new ProcessStartInfo(target.Text){UseShellExecute=true});if(viewPatch.Visible&&viewPatch.Checked)OpenPdf(Path.Combine(target.Text,@"PATCH_NOTES\BABEL_221_RELEASE_NOTES.pdf"));if(launch.Checked)Process.Start(new ProcessStartInfo(Path.Combine(target.Text,"BPM.exe")){WorkingDirectory=target.Text,UseShellExecute=true});if(remove.Checked){string helperDir=Path.Combine(Path.GetTempPath(),"BABEL_Recycle_"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(helperDir);string helper=ExtractResource("recycle.exe",Path.Combine(helperDir,"BABEL_RecycleHelper.exe"));string self=Assembly.GetExecutingAssembly().Location;string digest;using(var stream=File.OpenRead(self))using(var sha=System.Security.Cryptography.SHA256.Create())digest=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");var psi=new ProcessStartInfo(helper,Process.GetCurrentProcess().Id+" \""+self+"\" "+digest){UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden};Process.Start(psi);}Close();}catch(Exception ex){BrandDialog.Show(ex.Message,"완료 처리 오류");}}
 void Cleanup(){if(temp!=null)try{Directory.Delete(temp,true);}catch{}}
}

sealed class BrandProgress : Control {
 int maximum=100,value=0,phase=0;ProgressBarStyle style=ProgressBarStyle.Continuous;readonly System.Windows.Forms.Timer timer;
 public BrandProgress(){DoubleBuffered=true;timer=new System.Windows.Forms.Timer{Interval=70};timer.Tick+=(s,e)=>{phase=(phase+7)%Math.Max(1,Width+80);Invalidate();};}
 public int Maximum {get{return maximum;}set{maximum=Math.Max(1,value);this.value=Math.Min(this.value,maximum);Invalidate();}}
 public int Value {get{return value;}set{this.value=Math.Max(0,Math.Min(value,maximum));Invalidate();}}
 public ProgressBarStyle Style {get{return style;}set{style=value;if(style==ProgressBarStyle.Marquee)timer.Start();else timer.Stop();Invalidate();}}
 protected override void OnPaint(PaintEventArgs e){base.OnPaint(e);e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias; using(var path=RoundPanel.PathFor(new Rectangle(0,0,Width-1,Height-1),Height/2)){using(var back=new SolidBrush(Color.FromArgb(65,45,98)))e.Graphics.FillPath(back,path);e.Graphics.SetClip(path);}int width=style==ProgressBarStyle.Marquee?70:(int)((long)ClientSize.Width*value/maximum);int x=style==ProgressBarStyle.Marquee?phase-70:0;if(width>0)using(var fill=RoundPanel.PathFor(new Rectangle(x,0,Math.Max(1,width),Height-1),Height/2))using(var brush=new SolidBrush(Color.FromArgb(125,66,225)))e.Graphics.FillPath(brush,fill);}
 protected override void Dispose(bool disposing){if(disposing)timer.Dispose();base.Dispose(disposing);}
}

sealed class RoundPanel : Panel {
 public Color Fill=Color.FromArgb(35,29,52),Stroke=Color.FromArgb(90,65,130);public int Radius=14;
 public RoundPanel(){DoubleBuffered=true;BackColor=Color.Transparent;}
 public static System.Drawing.Drawing2D.GraphicsPath PathFor(Rectangle r,int radius){int d=Math.Min(radius*2,Math.Min(r.Width,r.Height));var p=new System.Drawing.Drawing2D.GraphicsPath();p.AddArc(r.X,r.Y,d,d,180,90);p.AddArc(r.Right-d,r.Y,d,d,270,90);p.AddArc(r.Right-d,r.Bottom-d,d,d,0,90);p.AddArc(r.X,r.Bottom-d,d,d,90,90);p.CloseFigure();return p;}
 public static void Clip(Control c,int radius){c.Resize+=(s,e)=>{if(c.Width>1&&c.Height>1)using(var p=PathFor(new Rectangle(0,0,c.Width,c.Height),radius))c.Region=new Region(p);};using(var p=PathFor(new Rectangle(0,0,c.Width,c.Height),radius))c.Region=new Region(p);}
 protected override void OnPaint(PaintEventArgs e){e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;e.Graphics.PixelOffsetMode=System.Drawing.Drawing2D.PixelOffsetMode.HighQuality;e.Graphics.CompositingQuality=System.Drawing.Drawing2D.CompositingQuality.HighQuality;using(var p=PathFor(new Rectangle(0,0,Width-1,Height-1),Radius)){using(var b=new SolidBrush(Fill))e.Graphics.FillPath(b,p);using(var pen=new Pen(Stroke,1.4f))e.Graphics.DrawPath(pen,p);}base.OnPaint(e);}
}
sealed class RoundButton : Button {
 public bool Secondary=false;
 public RoundButton(){FlatStyle=FlatStyle.Flat;FlatAppearance.BorderSize=0;SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer,true);Cursor=Cursors.Hand;}
 protected override void OnPaint(PaintEventArgs e){e.Graphics.Clear(Parent==null?Color.FromArgb(19,17,34):Parent.BackColor);e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;e.Graphics.PixelOffsetMode=System.Drawing.Drawing2D.PixelOffsetMode.HighQuality;e.Graphics.CompositingQuality=System.Drawing.Drawing2D.CompositingQuality.HighQuality;using(var p=RoundPanel.PathFor(new Rectangle(0,0,Width-1,Height-1),10)){using(var b=new System.Drawing.Drawing2D.LinearGradientBrush(ClientRectangle,Enabled?(Secondary?Color.FromArgb(57,48,77):Color.FromArgb(149,65,240)):Color.FromArgb(70,60,85),Enabled?(Secondary?Color.FromArgb(43,36,62):Color.FromArgb(89,33,185)):Color.FromArgb(55,48,65),90))e.Graphics.FillPath(b,p);using(var pen=new Pen(Color.FromArgb(160,93,232)))e.Graphics.DrawPath(pen,p);}TextRenderer.DrawText(e.Graphics,Text,Font,ClientRectangle,Enabled?ForeColor:Color.Silver,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);if(Focused&&ShowFocusCues){using(var pen=new Pen(Color.White)){pen.DashStyle=System.Drawing.Drawing2D.DashStyle.Dot;using(var p=RoundPanel.PathFor(new Rectangle(4,4,Width-9,Height-9),7))e.Graphics.DrawPath(pen,p);}}}
}
sealed class RoundCheck : CheckBox {
 public RoundCheck(){SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer,true);ForeColor=Color.White;Padding=new Padding(1);}
 protected override void OnPaintBackground(PaintEventArgs e){e.Graphics.Clear(Parent==null?Color.FromArgb(19,17,34):Parent.BackColor);}
 protected override void OnPaint(PaintEventArgs e){e.Graphics.Clear(Parent==null?Color.FromArgb(19,17,34):Parent.BackColor);e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;var r=new Rectangle(0,2,18,18);using(var p=RoundPanel.PathFor(r,5)){using(var b=new SolidBrush(Checked?Color.FromArgb(127,53,226):Color.FromArgb(35,29,52)))e.Graphics.FillPath(b,p);using(var pen=new Pen(Checked?Color.FromArgb(170,100,250):Color.FromArgb(125,112,145),1.5f))e.Graphics.DrawPath(pen,p);}if(Checked)using(var pen=new Pen(Color.White,2)){e.Graphics.DrawLines(pen,new[]{new Point(4,11),new Point(8,15),new Point(15,7)});}TextRenderer.DrawText(e.Graphics,Text,Font,new Point(26,1),ForeColor);}
 protected override void OnCheckedChanged(EventArgs e){base.OnCheckedChanged(e);Invalidate();}
}

sealed class BrandSidebar : Panel {
 public BrandSidebar(){DoubleBuffered=true;}
 protected override void OnPaint(PaintEventArgs e){base.OnPaint(e);var g=e.Graphics;g.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;using(var p=new System.Drawing.Drawing2D.GraphicsPath()){p.AddBezier(0,Height-100,100,Height-50,155,Height-235,Width,Height-210);p.AddLine(Width,Height,0,Height);p.CloseFigure();using(var b=new System.Drawing.Drawing2D.LinearGradientBrush(new Rectangle(0,Height-220,Width,220),Color.FromArgb(53,30,91),Color.FromArgb(29,20,52),45))g.FillPath(b,p);}using(var p=new System.Drawing.Drawing2D.GraphicsPath()){p.AddBezier(0,Height-55,115,Height-20,160,Height-165,Width,Height-150);p.AddLine(Width,Height,0,Height);p.CloseFigure();using(var b=new SolidBrush(Color.FromArgb(35,28,22,63)))g.FillPath(b,p);}}
}
sealed class Illustration : Control {
 public Illustration(){SetStyle(ControlStyles.SupportsTransparentBackColor,true);DoubleBuffered=true;BackColor=Color.Transparent;}
 protected override void OnPaint(PaintEventArgs e){var g=e.Graphics;g.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;g.ScaleTransform(Width/200f,Height/85f);using(var p=RoundPanel.PathFor(new Rectangle(65,0,130,67),9)){using(var b=new SolidBrush(Color.FromArgb(70,47,111)))g.FillPath(b,p);using(var pen=new Pen(Color.FromArgb(120,73,177)))g.DrawPath(pen,p);}using(var p=RoundPanel.PathFor(new Rectangle(0,23,132,60),9)){using(var b=new SolidBrush(Color.FromArgb(80,48,126)))g.FillPath(b,p);using(var pen=new Pen(Color.FromArgb(145,88,211)))g.DrawPath(pen,p);}using(var pen=new Pen(Color.FromArgb(170,112,235),3)){g.DrawLine(pen,15,34,41,34);g.DrawLines(pen,new[]{new Point(71,67),new Point(83,55),new Point(91,62),new Point(99,50),new Point(112,68)});} }
}

sealed class StepLabel : Label {
 public StepLabel(){SetStyle(ControlStyles.SupportsTransparentBackColor|ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer,true);}
 protected override void OnPaintBackground(PaintEventArgs e){using(var b=new SolidBrush(Parent==null?Color.FromArgb(25,19,44):Parent.BackColor))e.Graphics.FillRectangle(b,ClientRectangle);}
 protected override void OnPaint(PaintEventArgs e){e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;if(BackColor.A>0)using(var p=RoundPanel.PathFor(new Rectangle(0,0,Width-1,Height-1),12))using(var b=new System.Drawing.Drawing2D.LinearGradientBrush(ClientRectangle,Color.FromArgb(105,38,200),Color.FromArgb(45,25,76),0f))e.Graphics.FillPath(b,p);TextRenderer.DrawText(e.Graphics,Text,Font,new Rectangle(10,0,Width-10,Height),ForeColor,TextFormatFlags.Left|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);}
}
sealed class BrandDialog : Form {
#if TEST
 public static void CaptureForTest(string path){using(var d=new BrandDialog("선택한 폴더를 확인하고 다시 시도하세요.","설치 오류",MessageBoxButtons.OK)){d.Shown+=(s,e)=>{using(var bmp=new Bitmap(d.Width,d.Height)){d.DrawToBitmap(bmp,new Rectangle(0,0,d.Width,d.Height));bmp.Save(path,System.Drawing.Imaging.ImageFormat.Png);}d.Close();};d.ShowDialog();}}
#endif
 public static DialogResult Show(string text){return Show(text,"BABEL",MessageBoxButtons.OK,MessageBoxIcon.None);}
 public static DialogResult Show(string text,string title){return Show(text,title,MessageBoxButtons.OK,MessageBoxIcon.None);}
 public static DialogResult Show(string text,string title,MessageBoxButtons buttons,MessageBoxIcon icon){using(var d=new BrandDialog(text,title,buttons))return d.ShowDialog();}
 BrandDialog(string text,string title,MessageBoxButtons buttons){FormBorderStyle=FormBorderStyle.None;StartPosition=FormStartPosition.CenterScreen;BackColor=Color.FromArgb(35,27,54);ForeColor=Color.White;Font=new Font("Malgun Gothic",10);ClientSize=new Size(500,230);var headline=new Label {Text=title,AutoSize=true,Location=new Point(26,22),Font=new Font("Malgun Gothic",15,FontStyle.Bold),ForeColor=Color.White};Controls.Add(headline);var message=new Label {Text=text,AutoSize=false,Location=new Point(28,65),Size=new Size(444,100),ForeColor=Color.White};Controls.Add(message);int h=Math.Max(230,90+TextRenderer.MeasureText(text,Font,new Size(444,0),TextFormatFlags.WordBreak).Height+70);ClientSize=new Size(500,Math.Min(h,500));message.Height=ClientSize.Height-130;var ok=new RoundButton {Text=buttons==MessageBoxButtons.YesNo?"예":"확인",Location=new Point(buttons==MessageBoxButtons.YesNo?350:340,ClientSize.Height-54),Size=new Size(130,38),ForeColor=Color.White,DialogResult=buttons==MessageBoxButtons.YesNo?DialogResult.Yes:DialogResult.OK};Controls.Add(ok);AcceptButton=ok;if(buttons==MessageBoxButtons.YesNo){var no=new RoundButton {Text="아니요",Secondary=true,Location=new Point(210,ClientSize.Height-54),Size=new Size(130,38),ForeColor=Color.White,DialogResult=DialogResult.No};Controls.Add(no);CancelButton=no;}RoundPanel.Clip(this,14);}
 protected override void OnPaint(PaintEventArgs e){base.OnPaint(e);e.Graphics.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;using(var p=RoundPanel.PathFor(new Rectangle(0,0,Width-1,Height-1),14))using(var pen=new Pen(Color.FromArgb(143,85,209),1.5f))e.Graphics.DrawPath(pen,p);}
}

