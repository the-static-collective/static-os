package org.abundent.staticprobe;
import android.app.Activity; import android.os.Bundle; import android.widget.TextView; import android.view.Gravity;
public class Probe extends Activity {
 @Override public void onCreate(Bundle b){super.onCreate(b);TextView t=new TextView(this);t.setGravity(Gravity.CENTER);t.setTextSize(24);t.setText("STATIC PROBE\n\nIndependent organ invoked.\nReturn to the host with Back.");setContentView(t);}
}