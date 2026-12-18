package org.abundent.staticmobile;
import android.app.Activity; import android.content.Intent; import android.content.pm.PackageInstaller; import android.os.Bundle; import android.widget.Toast;
public class InstallResult extends Activity {
 @Override public void onCreate(Bundle b){super.onCreate(b);Intent i=getIntent();int status=i.getIntExtra(PackageInstaller.EXTRA_STATUS,PackageInstaller.STATUS_FAILURE);
 if(status==PackageInstaller.STATUS_PENDING_USER_ACTION){Intent confirmation=i.getParcelableExtra(Intent.EXTRA_INTENT);if(confirmation!=null){try{startActivity(confirmation);}catch(Exception e){Toast.makeText(this,"Open Static OS and retry installation",Toast.LENGTH_LONG).show();}}}
 else Toast.makeText(this,status==PackageInstaller.STATUS_SUCCESS?"Installer reported success; refresh host to verify":"Install not completed",Toast.LENGTH_LONG).show();
 finish();}
}