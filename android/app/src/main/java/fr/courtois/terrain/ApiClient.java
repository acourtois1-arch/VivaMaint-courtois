package fr.courtois.terrain;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URI;
import java.io.File;
import java.io.FileInputStream;
import java.util.Locale;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Client HTTPS en acces unique a VivaMaint. Aucun certificat invalide n'est accepte. */
public final class ApiClient {
    private static final String DEFAULT_BASE = "https://gmao.entreprise-courtois-88.fr";
    private static final String SERVER_KEY = "server_base";

    public static String getBase(Context context) {
        return context.getSharedPreferences("terrain", Context.MODE_PRIVATE)
                .getString(SERVER_KEY, DEFAULT_BASE);
    }

    /** Accepte uniquement une origine HTTPS sans identifiants, chemin ni query string. */
    public static String normalizeBase(String value) throws Exception {
        String raw = value == null ? "" : value.trim();
        URI uri = new URI(raw);
        if (!"https".equalsIgnoreCase(uri.getScheme()) || uri.getHost() == null
                || uri.getUserInfo() != null || uri.getRawQuery() != null
                || uri.getRawFragment() != null
                || (uri.getRawPath() != null && !uri.getRawPath().isEmpty()
                    && !"/".equals(uri.getRawPath()))
                || uri.getPort() > 65535 || uri.getPort() == 0) {
            throw new IllegalArgumentException("Saisir une adresse HTTPS valide : https://serveur.exemple.fr[:port]");
        }
        String host = uri.getHost().toLowerCase(Locale.ROOT);
        String port = uri.getPort() < 0 ? "" : ":" + uri.getPort();
        String authority = host.contains(":") ? "[" + host + "]" : host;
        return "https://" + authority + port;
    }

    public static void setBase(Context context, String value) throws Exception {
        context.getSharedPreferences("terrain", Context.MODE_PRIVATE).edit()
                .putString(SERVER_KEY, normalizeBase(value)).commit();
    }
    private ApiClient(){}

    private static String read(InputStream in) throws Exception {
        try(InputStream input=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buf=new byte[8192];int count;
            while((count=input.read(buf))!=-1)out.write(buf,0,count);
            return out.toString("UTF-8");
        }
    }

    private static Object request(Context context,String path,String method,JSONObject body,boolean auth) throws Exception {
        String base = getBase(context);
        URL url = new URL(path.startsWith("https://") ? path : base + path);
        URL expected = new URL(base);
        if (!"https".equalsIgnoreCase(url.getProtocol())
                || !expected.getHost().equalsIgnoreCase(url.getHost())
                || expected.getPort() != url.getPort()
                || !url.getPath().startsWith("/api/v1/")) {
            throw new IllegalArgumentException("Adresse API non autorisee");
        }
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
    public static JSONObject uploadReport(Context context,int controlId,File pdf)throws Exception{
        if(!pdf.exists() || pdf.length()<5 || pdf.length()>15*1024*1024)
            throw new IllegalArgumentException("Le PDF est absent ou trop volumineux.");
        String token=SecureToken.read(context);
        if(token.isEmpty())throw new IllegalStateException("Veuillez vous connecter");
        URL url=new URL(getBase(context)+"/api/v1/mobile/controles/"+controlId+"/rapport/");
        HttpURLConnection conn=(HttpURLConnection)url.openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setConnectTimeout(12000);
        conn.setReadTimeout(30000);
        conn.setDoOutput(true);
        conn.setRequestMethod("POST");
        String boundary="Courtois"+java.util.UUID.randomUUID().toString().replace("-","");
        conn.setRequestProperty("Authorization","Token "+token);
        conn.setRequestProperty("Content-Type","multipart/form-data; boundary="+boundary);
        conn.setRequestProperty("Accept","application/json");
        try{
            try(OutputStream stream=conn.getOutputStream();FileInputStream input=new FileInputStream(pdf)){
                String start="--"+boundary+"\r\n"+
                        "Content-Disposition: form-data; name=\"file\"; filename=\"controle.pdf\"\r\n"+
                        "Content-Type: application/pdf\r\n\r\n";
                stream.write(start.getBytes(StandardCharsets.UTF_8));
                byte[] bytes=new byte[8192];
                int n;
                while((n=input.read(bytes))!=-1)stream.write(bytes,0,n);
                stream.write(("\r\n--"+boundary+"--\r\n").getBytes(StandardCharsets.UTF_8));
            }
            int code=conn.getResponseCode();
            InputStream response=code>=400?conn.getErrorStream():conn.getInputStream();
            String raw=response==null?"":read(response);
            if(code<200||code>=300)throw new ApiFailure(code,raw);
            return new JSONObject(raw.isEmpty()?"{}":raw);
        }finally{conn.disconnect();}
    }

    /** Telechargement authentifie, contenu prive et borne a 20 Mio. */
    public static void downloadDocument(Context context,String path,File destination,boolean expectPdf)throws Exception{
        if(path==null||!path.matches("^/api/v1/mobile/(documents/[0-9]+/fichier/|controles/[0-9]+/rapport/)$"))
            throw new IllegalArgumentException("Document non autorise");
        URL url=new URL(getBase(context)+path);
        HttpURLConnection conn=(HttpURLConnection)url.openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setRequestMethod("GET");
        conn.setConnectTimeout(12000);
        conn.setReadTimeout(30000);
        String token=SecureToken.read(context);
        if(token.isEmpty())throw new IllegalStateException("Veuillez vous connecter");
        conn.setRequestProperty("Authorization","Token "+token);
        File tmp=new File(destination.getParentFile(),destination.getName()+".part");
        try{
            int status=conn.getResponseCode();
            if(status!=200)throw new ApiFailure(status,"Telechargement refuse");
            if(conn.getContentLengthLong()>20L*1024*1024)
                throw new IllegalStateException("Document superieur a 20 Mo");
            long total=0;
            try(InputStream input=conn.getInputStream();
                OutputStream output=new java.io.FileOutputStream(tmp)){
                byte[] bytes=new byte[8192];int n;
                while((n=input.read(bytes))!=-1){
                    total+=n;
                    if(total>20L*1024*1024)throw new IllegalStateException("Document trop volumineux");
                    output.write(bytes,0,n);
                }
            }
            if(total==0)throw new IllegalStateException("Fichier vide");
            if (expectPdf && !DocumentFile.hasPdfHeader(tmp)) {
                throw new java.io.IOException("La réponse du serveur ne contient pas un PDF valide.");
            }
            java.nio.file.Files.move(tmp.toPath(), destination.toPath(),
                    java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }finally{
            conn.disconnect();
            if(tmp.exists())tmp.delete();
        }
    }

    public static JSONObject switchWorkspace(Context context, String code, String password) throws Exception {
        JSONObject body = new JSONObject();
        body.put("code", code);
        body.put("password", password);
        return (JSONObject) request(context, "/api/v1/mobile/dossiers/changer/", "POST", body, true);
    }

    public static JSONObject getObject(Context context,String path)throws Exception{
        return (JSONObject)request(context,path,"GET",null,true);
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
