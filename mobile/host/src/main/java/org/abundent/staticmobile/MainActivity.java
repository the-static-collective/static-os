package org.abundent.staticmobile;
import android.app.*;import android.os.*;import android.content.*;import android.content.pm.*;import android.net.Uri;import android.provider.Settings;import android.widget.*;import android.view.View;import android.util.Base64;
import java.io.*;import java.net.*;import java.security.*;import java.util.*;import org.json.*;
public class MainActivity extends Activity {
 LinearLayout body,organs,workshop; EditText intention; Button demo; boolean livingInstall; static final int PERMISSION=43,CAPSULE=44;TextView status;EditText fingerprint,address;Button receive,local,remote,install;Release selected;byte[] envelope;File staged;boolean busy;final int OFFER=41,APK=42;
 android.content.SharedPreferences ledger;
 @Override public void onCreate(Bundle state){
 super.onCreate(state);ledger=getSharedPreferences("admissions",MODE_PRIVATE);
 ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);body=new LinearLayout(this);body.setOrientation(1);body.setPadding(24,24,24,24);scroll.addView(body);setContentView(scroll);
 text(body,"STATIC OS",32);text(body,"What would you like to do?",18);
 LinearLayout entry=new LinearLayout(this);entry.setOrientation(0);body.addView(entry);
 intention=new EditText(this);intention.setHint("Find, listen, receive…");intention.setSingleLine(true);intention.setInputType(android.text.InputType.TYPE_CLASS_TEXT);intention.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_GO);entry.addView(intention,new LinearLayout.LayoutParams(0,-2,1));
 button(entry,"Go",()->interpret());intention.setOnEditorActionListener((v,a,e)->{if(a==android.view.inputmethod.EditorInfo.IME_ACTION_GO){if(!busy)interpret();return true;}return false;});
 LinearLayout shortcuts=new LinearLayout(this);shortcuts.setOrientation(0);body.addView(shortcuts);
 shortcut(shortcuts,"Listen",()->openWeb("https://humkin.abundent.org/"));shortcut(shortcuts,"Files",()->openWeb("https://fileport.abundent.org/"));shortcut(shortcuts,"GrO",()->openWeb("https://github.com/the-static-collective/GrO"));
 status=text(body,"Ready. No account needed for the local test.",15);
 text(body,"Your organs",19);organs=new LinearLayout(this);organs.setOrientation(1);body.addView(organs);
 demo=button(body,"Receive test organ",()->receiveDemo());
 button(body,"Discover / receive from file",()->choose(CAPSULE,"*/*"));
 button(body,"Workshop & evidence",()->{workshop.setVisibility(workshop.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE);});
 workshop=new LinearLayout(this);workshop.setOrientation(1);body.addView(workshop);workshop.setVisibility(View.GONE);
 text(workshop,"Workshop — independent publisher trust and verification",18);
 text(workshop,"For external releases, enter a publisher fingerprint obtained independently. The bundled test key is not a production publisher.",14);
 fingerprint=new EditText(this);fingerprint.setHint("Publisher fingerprint (64 hex)");fingerprint.setSingleLine(true);workshop.addView(fingerprint);
 address=new EditText(this);address.setHint("Optional HTTPS envelope URL");address.setSingleLine(true);workshop.addView(address);
 receive=button(workshop,"Import envelope from Files",()->choose(OFFER,"*/*"));
 button(workshop,"Fetch envelope URL",()->{String u=address.getText().toString().trim(), f=pin();work(()->loadOffer(Release.read(openHttps(u),65536),f));});
 local=button(workshop,"Choose APK from Files",()->choose(APK,"*/*"));
 remote=button(workshop,"Try signed HTTPS mirrors",()->{final Release r=selected;work(()->{Release.require(r!=null,"Import an offer first");Exception last=new IOException("No mirrors");for(int i=0;i<r.roads.length();i++){try{verifyArtifact(openHttps(r.roads.getString(i)),r);return;}catch(Exception e){last=e;}}throw last;});});
 install=button(workshop,"Request Android installation",()->requestInstall());button(workshop,"Refresh installed organs",()->render());
 button(workshop,"View verified release details",()->{Release r=selected;if(r==null){message("No release selected.");return;}new AlertDialog.Builder(this).setTitle(r.label).setMessage("Package: "+r.pkg+"\nSHA-256: "+r.hash+"\nSigner: "+r.cert+"\nPublisher: "+r.authority+"\nSequence: "+r.seq).setPositiveButton("Close",null).show();});
 render();controls();
 }
 void shortcut(LinearLayout row,String name,Runnable action){Button b=new Button(this);b.setText(name);b.setAllCaps(false);row.addView(b,new LinearLayout.LayoutParams(0,-2,1));b.setOnClickListener(v->{if(!busy)action.run();});}
 void openWeb(String url){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception e){message("No browser available.");}}
 void interpret(){
 String raw=intention.getText().toString();switch(HumanIntent.interpret(raw)){
 case ORIENT: message("You are in Static OS. Installed organs are below. The three shortcuts open web or source surfaces.");break;
 case DISCOVER: message("Receive the local test organ, or choose a capability capsule from Files. No remote catalog is connected yet.");break;
 case LISTEN:openWeb("https://humkin.abundent.org/");break;
 case FILES:openWeb("https://fileport.abundent.org/");break;
 case GRO:openWeb("https://github.com/the-static-collective/GrO");break;
 case RECEIVE_TEST:receiveDemo();break;
 case HUMAN_GATES:message("No action is waiting for you unless you choose to receive an organ. Android requires installation consent.");break;
 case EVIDENCE:workshop.setVisibility(View.VISIBLE);message("Verification and publisher details are in Workshop.");break;
 default:message("I don't have a supported move for that yet. Try listen, files, GrO, receive test organ, or what can I do?");}
 }
 void receiveDemo(){work(()->{
 byte[] b=Release.read(getAssets().open("demo/envelope.json"),65536);
 String f=new String(Release.read(getAssets().open("demo/fingerprint.txt"),256),java.nio.charset.StandardCharsets.US_ASCII).trim();
 Release r=Release.verify(b,f,true);Release.require(r.id.equals("static.probe")&&r.pkg.equals("org.abundent.staticprobe.living"),"Unexpected test identity");checkFloor(r);
 File apk=stageArtifact(getAssets().open("demo/probe.apk"),r);
 runOnUiThread(()->{selectVerified(b,r,apk);livingInstall=true;message("Test organ verified. Android will ask before installing.");});
 });}
 void receiveCapsule(Uri uri,String f){work(()->{
 byte[] b=null; File raw=null;
 try(java.util.zip.ZipInputStream z=new java.util.zip.ZipInputStream(getContentResolver().openInputStream(uri))){
 java.util.zip.ZipEntry e; int count=0;
 while((e=z.getNextEntry())!=null){Release.require(++count<=2&&!e.isDirectory(),"Capsule must contain exactly envelope.json and probe.apk");String n=e.getName();
 if(n.equals("envelope.json")&&b==null){ByteArrayOutputStream o=new ByteArrayOutputStream();copyBounded(z,o,65536);b=o.toByteArray();}
 else if(n.equals("probe.apk")&&raw==null){raw=File.createTempFile("capsule-",".apk",getCacheDir());try(FileOutputStream o=new FileOutputStream(raw)){copyBounded(z,o,100L*1024*1024);}}
 else throw new IOException("Unexpected or duplicate capsule member");z.closeEntry();}
 Release.require(b!=null&&raw!=null,"Incomplete capsule");Release r=Release.verify(b,f,true);checkFloor(r);File apk=stageArtifact(new FileInputStream(raw),r);final byte[] signed=b;
 runOnUiThread(()->{selectVerified(signed,r,apk);livingInstall=true;message("Verified "+r.label+". Android will ask before installing.");});
 }finally{if(raw!=null)raw.delete();}
 });}
 static void copyBounded(InputStream in,OutputStream out,long cap)throws Exception{byte[] buf=new byte[32768];long total=0;int n;while((n=in.read(buf))!=-1){total+=n;Release.require(total<=cap,"Capsule member too large");out.write(buf,0,n);}}
 void selectVerified(byte[] b,Release r,File apk){if(staged!=null)staged.delete();selected=r;envelope=b;staged=apk;}
 String pin(){return fingerprint.getText().toString().trim().toLowerCase(Locale.ROOT);}
 TextView text(LinearLayout p,String s,int size){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setPadding(0,10,0,10);p.addView(t);return t;}
 Button button(LinearLayout p,String title,Runnable action){Button b=new Button(this);b.setText(title);b.setAllCaps(false);p.addView(b);b.setOnClickListener(v->{if(!busy)action.run();});return b;}
 void link(String title,String url){button(body,title,()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception e){message("No browser available");}});}
 void message(String s){status.setText(s);}
 void controls(){demo.setEnabled(!busy);receive.setEnabled(!busy);local.setEnabled(!busy&&selected!=null);remote.setEnabled(!busy&&selected!=null);install.setEnabled(!busy&&selected!=null&&staged!=null);}
 interface Job{void run()throws Exception;}
 void work(Job j){if(busy)return;busy=true;controls();message("Working…");new Thread(()->{try{j.run();}catch(Exception e){runOnUiThread(()->message("Stopped: "+e.getMessage()));}finally{runOnUiThread(()->{busy=false;controls();render();if(livingInstall){livingInstall=false;requestInstall(true);}});}}).start();}
 void choose(int code,String type){Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType(type).addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,code);}
 @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request==PERMISSION){if(getPackageManager().canRequestPackageInstalls())requestInstall(true);else message("Installation permission was not granted. Nothing installed.");return;}if(result!=RESULT_OK||data==null||data.getData()==null)return;Uri uri=data.getData();if(request==CAPSULE){String f=pin();if(f.isEmpty()){workshop.setVisibility(View.VISIBLE);message("For an external capsule, enter its independently checked publisher fingerprint in Workshop once, then select the file again.");return;}receiveCapsule(uri,f);}else if(request==OFFER){String f=pin();work(()->loadOffer(Release.read(getContentResolver().openInputStream(uri),65536),f));}else if(request==APK){Release r=selected;work(()->verifyArtifact(getContentResolver().openInputStream(uri),r));}}
 void loadOffer(byte[] b,String f)throws Exception{runOnUiThread(()->{selected=null;envelope=null;staged=null;controls();});Release r=Release.verify(b,f,true);checkFloor(r);runOnUiThread(()->{selected=r;envelope=b;staged=null;message("Verified OFFER (not installed): "+r.label+"\n"+r.pkg+" · version "+r.version+"\nSHA-256 "+r.hash+"\nSigner "+r.cert+"\nSelect APK or mirrors.");controls();});}
 void checkFloor(Release r)throws Exception{String old=ledger.getString(r.id,null);if(old==null)return;JSONObject o=new JSONObject(old);Release.require(o.getString("authority").equals(r.authority),"Authority change requires review");long floor=o.getLong("sequence");Release.require(r.seq>=floor&&(r.seq!=floor||o.getString("payloadHash").equals(r.payloadHash)),"Rollback or sequence equivocation");}
 InputStream openHttps(String url)throws Exception{URL u=new URL(url);for(int i=0;i<5;i++){Release.require("https".equals(u.getProtocol())&&u.getUserInfo()==null,"HTTPS without URL credentials required");HttpURLConnection c=(HttpURLConnection)u.openConnection();c.setConnectTimeout(10000);c.setReadTimeout(15000);c.setInstanceFollowRedirects(false);int code=c.getResponseCode();if(code>=300&&code<400){String loc=c.getHeaderField("Location");c.disconnect();Release.require(loc!=null,"Bad redirect");u=new URL(u,loc);continue;}if(code!=200){c.disconnect();throw new IOException("HTTP "+code);}final HttpURLConnection connection=c;return new FilterInputStream(c.getInputStream()){@Override public void close()throws IOException{try{super.close();}finally{connection.disconnect();}}};}throw new IOException("Too many redirects");}
 File stageArtifact(InputStream stream,Release r)throws Exception{if(stream==null)throw new IOException("No bytes");File tmp=File.createTempFile("incoming-",".apk",getCacheDir());try{Release.require(r!=null,"No offer");MessageDigest md=MessageDigest.getInstance("SHA-256");long total=0;try(InputStream in=stream;FileOutputStream out=new FileOutputStream(tmp)){byte[] buf=new byte[32768];int n;while((n=in.read(buf))!=-1){total+=n;Release.require(total<=r.bytes,"Too many bytes");md.update(buf,0,n);out.write(buf,0,n);}}Release.require(total==r.bytes&&Release.hex(md.digest()).equals(r.hash),"Artifact size/hash mismatch");checkArchive(tmp,r);return tmp;}catch(Exception e){tmp.delete();throw e;}}
 void verifyArtifact(InputStream stream,Release r)throws Exception{File tmp=stageArtifact(stream,r);runOnUiThread(()->{if(staged!=null)staged.delete();staged=tmp;message("Verified "+r.label+". Request installation in Workshop.");controls();});}
 int flags(){return Build.VERSION.SDK_INT>=28?PackageManager.GET_SIGNING_CERTIFICATES:PackageManager.GET_SIGNATURES;}
 boolean matches(PackageInfo p,Release r)throws Exception{if(p==null||!r.pkg.equals(p.packageName))return false;long v=Build.VERSION.SDK_INT>=28?p.getLongVersionCode():p.versionCode;if(v!=r.version)return false;android.content.pm.Signature[] ss=Build.VERSION.SDK_INT>=28?(p.signingInfo==null?null:p.signingInfo.getApkContentsSigners()):p.signatures;return ss!=null&&ss.length==1&&Release.sha(ss[0].toByteArray()).equals(r.cert);}
 void checkArchive(File apk,Release r)throws Exception{Release.require(matches(getPackageManager().getPackageArchiveInfo(apk.getAbsolutePath(),flags()),r),"APK package/version/certificate mismatch");}
 void requestInstall(){requestInstall(false);} void requestInstall(boolean explicitReceive){final Release r=selected;final File apk=staged;final byte[] signed=envelope;if(r==null||apk==null)return;if(!getPackageManager().canRequestPackageInstalls()){message("Android requires permission to install from Static OS.");Intent settings=new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName()));if(explicitReceive)startActivityForResult(settings,PERMISSION);else startActivity(settings);return;}
 Runnable proceed=()->work(()->{Release.require(r.expires>System.currentTimeMillis()/1000,"Offer expired");checkFloor(r);checkArchive(apk,r);JSONObject row=new JSONObject().put("authority",r.authority).put("sequence",r.seq).put("payloadHash",r.payloadHash).put("envelope",Base64.encodeToString(signed,Base64.NO_WRAP));Release.require(ledger.edit().putString(r.id,row.toString()).commit(),"Cannot persist admission");
 PackageInstaller pi=getPackageManager().getPackageInstaller();PackageInstaller.SessionParams p=new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);p.setAppPackageName(r.pkg);p.setSize(r.bytes);if(Build.VERSION.SDK_INT>=31)p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_REQUIRED);int sid=pi.createSession(p);
 try(PackageInstaller.Session s=pi.openSession(sid)){try(InputStream in=new FileInputStream(apk);OutputStream out=s.openWrite("base.apk",0,r.bytes)){byte[] b=new byte[32768];int n;while((n=in.read(b))!=-1)out.write(b,0,n);s.fsync(out);}Intent callback=new Intent(this,InstallResult.class);PendingIntent pending=PendingIntent.getActivity(this,sid,callback,PendingIntent.FLAG_UPDATE_CURRENT| (Build.VERSION.SDK_INT>=31?PendingIntent.FLAG_MUTABLE:0));s.commit(pending.getIntentSender());}catch(Exception e){try{pi.abandonSession(sid);}catch(Exception ignored){}throw e;}
 runOnUiThread(()->message("Installation requested. Return here to open the organ after Android confirms."));});if(explicitReceive){proceed.run();}else new AlertDialog.Builder(this).setTitle("Admit "+r.label+"?").setMessage("Record local admission and ask Android to install this verified APK.").setNegativeButton("Cancel",null).setPositiveButton("Admit and request",(d,w)->proceed.run()).show();}
 @Override protected void onResume(){super.onResume();if(organs!=null)render();}
 void render(){organs.removeAllViews();if(ledger.getAll().isEmpty()){text(organs,"Nothing received yet.",14);return;}for(String id:new TreeSet<>(ledger.getAll().keySet())){try{JSONObject o=new JSONObject(ledger.getString(id,""));Release r=Release.verify(Base64.decode(o.getString("envelope"),Base64.DEFAULT),o.getString("authority"),false);boolean installed=false;try{installed=matches(getPackageManager().getPackageInfo(r.pkg,flags()),r);}catch(PackageManager.NameNotFoundException ignored){}if(installed){button(organs,"Open "+r.label,()->{try{Release.require(matches(getPackageManager().getPackageInfo(r.pkg,flags()),r),"Installed identity changed");Intent launch=getPackageManager().getLaunchIntentForPackage(r.pkg);Release.require(launch!=null,"No launch surface");startActivity(launch);}catch(Exception e){message(e.getMessage());}});}else text(organs,r.label+" · admitted / matching installation not observed",14);}catch(Exception e){text(organs,id+" · receipt unreadable",14);}}}
}