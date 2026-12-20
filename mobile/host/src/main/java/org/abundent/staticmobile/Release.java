package org.abundent.staticmobile;
import android.util.Base64; import org.json.*; import java.security.*; import java.security.spec.*; import java.nio.charset.StandardCharsets; import java.io.*; import java.util.Locale;
final class Release {
 static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte v:b)s.append(String.format(Locale.ROOT,"%02x",v&255));return s.toString();}
 static String sha(byte[] b)throws Exception{return hex(MessageDigest.getInstance("SHA-256").digest(b));}
 static String str(JSONObject j,String k)throws Exception{Object v=j.get(k);if(!(v instanceof String))throw new IOException("Not a string: "+k);return (String)v;}
 static long num(JSONObject j,String k)throws Exception{Object v=j.get(k);if(!(v instanceof Integer || v instanceof Long))throw new IOException("Not an integer: "+k);return ((Number)v).longValue();}
 static void require(boolean yes,String reason)throws Exception{if(!yes)throw new IOException(reason);}
 static byte[] read(InputStream in,int limit)throws Exception{try(InputStream src=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[8192];int n;while((n=src.read(b))!=-1){require(out.size()+n<=limit,"Input too large");out.write(b,0,n);}return out.toByteArray();}}
 final JSONObject payload,artifact,adapter;final String id,label,pkg,hash,cert,authority,payloadHash;final long seq,expires,bytes,version;final JSONArray roads;
 private Release(JSONObject p,String auth,String ph,boolean fresh)throws Exception{
 payload=p;authority=auth;payloadHash=ph;require(str(p,"schema").equals("static.capability.release/v1"),"Unknown release schema");id=str(p,"id");label=str(p,"label");require(id.matches("[a-z0-9]+([.-][a-z0-9]+)+")&&id.length()<=128&&label.length()>0&&label.length()<=80,"Bad identity");
 seq=num(p,"sequence");expires=num(p,"expires");require(seq>0&&(!fresh||expires>System.currentTimeMillis()/1000),"Expired or invalid release");require(str(p,"habitat").equals("android"),"Not an Android artifact");
 artifact=p.getJSONObject("artifact");adapter=p.getJSONObject("adapter");hash=str(artifact,"sha256");bytes=num(artifact,"bytes");roads=artifact.getJSONArray("providers");require(hash.matches("[0-9a-f]{64}")&&bytes>0&&bytes<=100L*1024*1024&&roads.length()<=8&&str(artifact,"mediaType").equals("application/vnd.android.package-archive"),"Invalid artifact");
 for(int i=0;i<roads.length();i++)require(roads.get(i) instanceof String && roads.getString(i).startsWith("https://"),"Only HTTPS mirror roads");
 pkg=str(adapter,"packageName");cert=str(adapter,"certificateSha256");version=num(adapter,"versionCode");require(pkg.matches("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+")&&cert.matches("[0-9a-f]{64}")&&version>0,"Bad package identity");
 JSONArray offers=p.getJSONArray("offers");require(offers.length()<=32,"Too many offers");boolean launch=false;for(int i=0;i<offers.length();i++)if("android.launch/v1".equals(offers.get(i)))launch=true;require(launch,"No supported launch contract");
 }
 static Release verify(byte[] envelope,String fingerprint,boolean fresh)throws Exception{
 JSONObject e=new JSONObject(new String(envelope,StandardCharsets.UTF_8));require(str(e,"schema").equals("static.capability.envelope/v1"),"Unknown envelope");
 byte[] key=Base64.decode(str(e,"publicKey"),Base64.DEFAULT), data=Base64.decode(str(e,"payload"),Base64.DEFAULT), sig=Base64.decode(str(e,"signature"),Base64.DEFAULT);
 String auth=sha(key);require(fingerprint.matches("[0-9a-f]{64}")&&MessageDigest.isEqual(auth.getBytes(StandardCharsets.US_ASCII),fingerprint.getBytes(StandardCharsets.US_ASCII)),"Untrusted fingerprint");
 PublicKey pk=KeyFactory.getInstance("EC").generatePublic(new X509EncodedKeySpec(key));require(pk instanceof java.security.interfaces.ECPublicKey && ((java.security.interfaces.ECPublicKey)pk).getParams().getOrder().bitLength()==256,"Expected P-256 key");
 Signature verifier=Signature.getInstance("SHA256withECDSA");verifier.initVerify(pk);verifier.update(data);require(verifier.verify(sig),"Invalid release signature");
 return new Release(new JSONObject(new String(data,StandardCharsets.UTF_8)),auth,sha(data),fresh);
 }
}