using System;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using System.Security.Cryptography;
[ComImport,Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IShellItem {
 [PreserveSig] int BindToHandler(IntPtr context,ref Guid handler,ref Guid iid,out IntPtr result);
 [PreserveSig] int GetParent(out IShellItem parent);
 [PreserveSig] int GetDisplayName(uint type,out IntPtr name);
 [PreserveSig] int GetAttributes(uint mask,out uint attributes);
 [PreserveSig] int Compare(IShellItem other,uint hint,out int order);
}
[ComImport,Guid("00adb003-bde9-45c6-8e29-d09f9353e108"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface ITransferSource {
 [PreserveSig] int Advise(IntPtr sink,out uint cookie);
 [PreserveSig] int Unadvise(uint cookie);
 [PreserveSig] int SetProperties(IntPtr properties);
 [PreserveSig] int OpenItem(IShellItem item,uint flags,ref Guid iid,out IntPtr obj);
 [PreserveSig] int MoveItem(IShellItem item,IShellItem parent,[MarshalAs(UnmanagedType.LPWStr)]string name,uint flags,out IShellItem moved);
 [PreserveSig] int RecycleItem(IShellItem source,IShellItem parent,uint flags,out IShellItem recycled);
}
static class RecycleHelper {
 [DllImport("shell32.dll",CharSet=CharSet.Unicode,PreserveSig=true)] static extern int SHCreateItemFromParsingName(string path,IntPtr context,ref Guid iid,out IShellItem item);
 [DllImport("shell32.dll",PreserveSig=true)] static extern int SHGetKnownFolderItem(ref Guid folder,uint flags,IntPtr token,ref Guid iid,out IShellItem item);
 [STAThread] static int Main(string[] args){
  try{
   if(args.Length!=3)throw new ArgumentException("인수가 올바르지 않습니다.");int pid=Int32.Parse(args[0]);string path=Path.GetFullPath(args[1]);string expected=args[2];
   if(pid>0)try{using(var p=Process.GetProcessById(pid))if(!p.WaitForExit(60000))throw new IOException("설치기가 아직 종료되지 않았습니다.");}catch(ArgumentException){}
   if(!File.Exists(path))throw new FileNotFoundException("파일이 없습니다.",path);using(var f=File.OpenRead(path))using(var sha=SHA256.Create()){string actual=BitConverter.ToString(sha.ComputeHash(f)).Replace("-","");if(!String.Equals(expected,actual,StringComparison.OrdinalIgnoreCase))throw new IOException("설치 파일이 변경되어 이동하지 않았습니다.");}
   if(new DriveInfo(Path.GetPathRoot(path)).DriveType!=DriveType.Fixed)throw new IOException("고정 로컬 드라이브에서만 휴지통 이동을 지원합니다.");
   Guid iid=new Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"), folderId=new Guid("B7534046-3ECB-4C18-BE4E-64CD4CB7D6AC"),bhid=new Guid("D5E346A1-F753-4932-B403-4574800E2498"),transferId=new Guid("00ADB003-BDE9-45C6-8E29-D09F9353E108");
   IShellItem source,parent,bin,moved;Marshal.ThrowExceptionForHR(SHCreateItemFromParsingName(path,IntPtr.Zero,ref iid,out source));Marshal.ThrowExceptionForHR(source.GetParent(out parent));Marshal.ThrowExceptionForHR(SHGetKnownFolderItem(ref folderId,0,IntPtr.Zero,ref iid,out bin));IntPtr transfer;Marshal.ThrowExceptionForHR(parent.BindToHandler(IntPtr.Zero,ref bhid,ref transferId,out transfer));
   ITransferSource op=(ITransferSource)Marshal.GetObjectForIUnknown(transfer);Marshal.Release(transfer);int hr=op.RecycleItem(source,bin,0,out moved);Marshal.ThrowExceptionForHR(hr);if(moved==null || File.Exists(path))throw new IOException("휴지통 이동을 확인할 수 없습니다.");return 0;
  }catch(Exception ex){MessageBox.Show("휴지통으로 이동하지 못했습니다. 설치 파일을 보존합니다.\n"+ex.Message,"BABEL",MessageBoxButtons.OK,MessageBoxIcon.Warning);return 1;}
 }
}
