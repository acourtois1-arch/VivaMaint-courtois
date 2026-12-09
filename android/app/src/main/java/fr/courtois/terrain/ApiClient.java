package fr.courtois.terrain;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Client HTTPS en acces unique a VivaMaint. Aucun certificat invalide n'est accepte. */
public final class ApiClient {
    public static final String BASE = "https://gmao.entreprise-courtois-88.fr";
    private ApiClient(){}

    private static String read(InputStream in) throws Exception {
        try(InputStream input=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buf=new byte[8192];int count;
            while((count=input.read(buf))!=-1)out.write(buf,0,count);
            return out.toString("UTF-8");
        }
    }

    private static Object request(Context context,String path,String method,JSONObject body,boolean auth) throws Exception {
        URL url = new URL(path.startsWith("https://")?path:BASE+path);
        if(!"https".equals(url.getProtocol()) || !BASE.equals(url.getProtocol()+"://"+url.getHost()))
            throw new IllegalArgumentException("Adresse API non autorisee");
        HttpURLConnection conn=(HttpURLConnection)url.openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setRequestMethod(method);conn.setConnectTimeout(12000);conn.setReadTimeout(20000);
        conn.setRequestProperty("Accept","application/json");
        if(auth) {
            String token=SecureToken.read(context);
            if(token.isEmpty())throw new IllegalStateException("Veuillez vous connecter");
            conn.setRequestProperty("Authorization","Token "+token);
        }
        try {
            if(body!=null){
                conn.setDoOutput(true);conn.setRequestProperty("Content-Type","application/json; charset=utf-8");
                byte[] bytes=body.toString().getBytes(StandardCharsets.UTF_8);
                try(OutputStream output=conn.getOutputStream()){output.write(bytes);}
            }
            int code=conn.getResponseCode();
            InputStream response=code>=400?conn.getErrorStream():conn.getInputStream();
            String raw=response==null?"":read(response);
            if(code<200 || code>=300)throw new ApiFailure(code,raw);
            String trimmed=raw.trim();
            if(trimmed.startsWith("["))return new JSONArray(trimmed);
            return new JSONObject(trimmed.isEmpty()?"{}":trimmed);
        }finally{conn.disconnect();}
    }
    public static final class ApiFailure extends Exception{
        public final int status;
        ApiFailure(int code,String message){super("HTTP "+code+" : "+message.substring(0,Math.min(message.length(),200)));status=code;}
    }
    public static JSONObject login(Context context,String username,String password)throws Exception{
        JSONObject body=new JSONObject();body.put("username",username);body.put("password",password);
        return (JSONObject)request(context,"/api/v1/mobile/login/","POST",body,false);
    }
    public static JSONObject command(Context context,JSONObject operation)throws Exception{
        return (JSONObject)request(context,"/api/v1/mobile/operations/","POST",operation,true);
    }
    public static void logout(Context context)throws Exception{
        request(context,"/api/v1/mobile/logout/","POST",new JSONObject(),true);
    }
    public static List<JSONObject> all(Context context,String path)throws Exception{
        List<JSONObject> result=new ArrayList<>();
        String next=path;
        int pages=0;
        while(next!=null&&!next.isEmpty()){
            if(++pages>1000)throw new IllegalStateException("Pagination excessive");
            Object obj=request(context,next,"GET",null,true);
            if(obj instanceof JSONArray){
                JSONArray a=(JSONArray)obj;
                for(int i=0;i<a.length();i++)result.add(a.getJSONObject(i));
                next=null;
            }else{
                JSONObject o=(JSONObject)obj;JSONArray a=o.optJSONArray("results");
                if(a==null)throw new IllegalStateException("Reponse inattendue de l'API");
                for(int i=0;i<a.length();i++)result.add(a.getJSONObject(i));
                next=o.isNull("next")?null:o.optString("next");
                if(next!=null&&next.isEmpty())next=null;
            }
        }
        return result;
    }
}
