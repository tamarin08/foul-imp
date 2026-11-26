$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Runtime,System.Runtime.InteropServices,System.Private.Windows.GdiPlus,System.Private.Windows.Core -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class ImpAssets {
 public static Rectangle Bounds(Bitmap b) {
  var r = new Rectangle(0,0,b.Width,b.Height);
  var d = b.LockBits(r, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
  try {
   byte[] bytes = new byte[Math.Abs(d.Stride)*b.Height]; Marshal.Copy(d.Scan0,bytes,0,bytes.Length);
   int left=b.Width,top=b.Height,right=0,bottom=0;
   for(int y=0;y<b.Height;y++) for(int x=0;x<b.Width;x++) if(bytes[y*d.Stride+x*4+3]>0) {
    left=Math.Min(left,x);top=Math.Min(top,y);right=Math.Max(right,x+1);bottom=Math.Max(bottom,y+1);
   }
   return Rectangle.FromLTRB(left,top,right,bottom);
  } finally { b.UnlockBits(d); }
 }
 public static void Resize(Bitmap source, Rectangle crop, string path, int size) {
  using(var output=new Bitmap(size,size,PixelFormat.Format32bppArgb))
  using(var g=Graphics.FromImage(output))
  using(var attrs=new ImageAttributes()) {
   g.Clear(Color.Transparent);
   g.CompositingMode=System.Drawing.Drawing2D.CompositingMode.SourceCopy;
   g.CompositingQuality=System.Drawing.Drawing2D.CompositingQuality.HighQuality;
   g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
   g.PixelOffsetMode=System.Drawing.Drawing2D.PixelOffsetMode.HighQuality;
   attrs.SetWrapMode(System.Drawing.Drawing2D.WrapMode.TileFlipXY);
   double scale=(size-16.0)/Math.Max(crop.Width,crop.Height);
   int w=(int)Math.Round(crop.Width*scale),h=(int)Math.Round(crop.Height*scale);
   g.DrawImage(source,new Rectangle((size-w)/2,(size-h)/2,w,h),crop.X,crop.Y,crop.Width,crop.Height,GraphicsUnit.Pixel,attrs);
   output.Save(path,ImageFormat.Png);
  }
 }
}
'@
$root = Split-Path -Parent $PSScriptRoot
$mapping = [ordered]@{gloating='foulimp-gloating.png';jovial='foulimp-jovial.png';neutral='foulimp-neutral.png';peeved='foulimp-peevedpng.png';questioning='foulimp-questioning.png';smug='foulimp-smug.png';sobbing='foulimp-sobbing.png';at_a_loss='foulimp-atalossforwords.png';disappointed='foulimp-dissapointed.png';frustrated='foulimp-frustrated.png'}
$bounds = $null
$details = @()
foreach ($entry in $mapping.GetEnumerator()) {
 $path = Join-Path $root "assets/original/$($entry.Value)"
 $b = [System.Drawing.Bitmap]::new($path)
 try {
  $rect=[ImpAssets]::Bounds($b)
  if ($null -eq $bounds) { $bounds=$rect } else { $bounds=[System.Drawing.Rectangle]::Union($bounds,$rect) }
  $details += @{id=$entry.Key;source=$entry.Value;width=$b.Width;height=$b.Height;alphaBounds=@($rect.Left,$rect.Top,$rect.Right,$rect.Bottom);sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLower()}
 } finally {$b.Dispose()}
}
foreach ($entry in $mapping.GetEnumerator()) {
 $b = [System.Drawing.Bitmap]::new((Join-Path $root "assets/original/$($entry.Value)"))
 try {foreach ($size in @(256,384,512,1024)) { [ImpAssets]::Resize($b,$bounds,(Join-Path $root "assets/sprites/$($entry.Key)-$size.png"),$size) }} finally {$b.Dispose()}
}
$icon=[System.Drawing.Bitmap]::new((Join-Path $root 'assets/original/foulimpiconfull.png'))
try {[ImpAssets]::Resize($icon,([ImpAssets]::Bounds($icon)),(Join-Path $root 'assets/icon/foul-imp-256.png'),256)} finally {$icon.Dispose()}
$bytes=[IO.File]::ReadAllBytes((Join-Path $root 'assets/icon/foul-imp-256.png'))
$stream=[IO.File]::Create((Join-Path $root 'assets/icon/foul-imp.ico'))
$writer=[IO.BinaryWriter]::new($stream)
try {
 $writer.Write([uint16]0);$writer.Write([uint16]1);$writer.Write([uint16]1)
 $writer.Write([byte]0);$writer.Write([byte]0);$writer.Write([byte]0);$writer.Write([byte]0)
 $writer.Write([uint16]1);$writer.Write([uint16]32);$writer.Write([uint32]$bytes.Length);$writer.Write([uint32]22);$writer.Write($bytes)
} finally {$writer.Dispose()}
@{schemaVersion=1;commonCrop=@($bounds.Left,$bounds.Top,$bounds.Right,$bounds.Bottom);padding='8 output pixels per edge; source flames already touch top';sizes=@(256,384,512,1024);expressions=$details} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $root 'assets/sprites/manifest.json') -Encoding utf8
Write-Output "Prepared $($mapping.Count) registered expressions. Common crop: $bounds"
