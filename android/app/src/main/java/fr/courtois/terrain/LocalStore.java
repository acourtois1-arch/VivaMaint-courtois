package fr.courtois.terrain;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Cache local et file de commandes durables, conserves apres redemarrage. */
public final class LocalStore extends SQLiteOpenHelper {
    public LocalStore(Context context) { super(context, "courtois-terrain.db", null, 5); }

    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE equipment (id INTEGER PRIMARY KEY, code TEXT, name TEXT, qr TEXT, body TEXT)");
        db.execSQL("CREATE TABLE items (id INTEGER PRIMARY KEY, code TEXT, name TEXT, body TEXT)");
        db.execSQL("CREATE TABLE barcodes (value TEXT PRIMARY KEY, item_id INTEGER)");
        db.execSQL("CREATE TABLE warehouses (id INTEGER PRIMARY KEY, code TEXT, body TEXT)");
        db.execSQL("CREATE TABLE controls (id INTEGER PRIMARY KEY, equipment_id INTEGER, body TEXT)");
        db.execSQL("CREATE TABLE pending (uuid TEXT PRIMARY KEY, kind TEXT, payload TEXT, last_error TEXT DEFAULT '', attachment_path TEXT DEFAULT '')");
        db.execSQL("CREATE TABLE movements (id INTEGER PRIMARY KEY, item_id INTEGER, equipment_id INTEGER, body TEXT)");
        db.execSQL("CREATE TABLE metadata (name TEXT PRIMARY KEY, body TEXT)");
        db.execSQL("CREATE TABLE maintenance (id INTEGER PRIMARY KEY, equipment_id INTEGER NOT NULL, body TEXT NOT NULL)");
    }
    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        if(oldVersion < 2) {
            db.execSQL("CREATE TABLE IF NOT EXISTS movements (id INTEGER PRIMARY KEY, item_id INTEGER, equipment_id INTEGER, body TEXT)");
        }
        if(oldVersion < 3) {
            db.execSQL("ALTER TABLE pending ADD COLUMN attachment_path TEXT DEFAULT ''");
        }
        if(oldVersion < 4) {
            db.execSQL("CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, body TEXT)");
        }
        if(oldVersion < 5) {
            db.execSQL("CREATE TABLE IF NOT EXISTS maintenance (id INTEGER PRIMARY KEY, equipment_id INTEGER NOT NULL, body TEXT NOT NULL)");
        }
    }

    private static void put(SQLiteDatabase db, String table, ContentValues cv) {
        db.insertWithOnConflict(table, null, cv, SQLiteDatabase.CONFLICT_REPLACE);
    }

    public synchronized void putEquipment(List<JSONObject> rows) throws Exception {
        SQLiteDatabase db = getWritableDatabase(); db.beginTransaction();
        try {
            for(JSONObject x: rows) {
                ContentValues cv = new ContentValues();
                cv.put("id", x.getInt("id")); cv.put("code", x.optString("code"));
                cv.put("name", x.optString("designation")); cv.put("qr", x.optString("qr_token"));
                cv.put("body", x.toString()); put(db,"equipment",cv);
            }
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
    }
    public synchronized void putItems(List<JSONObject> rows) throws Exception {
        SQLiteDatabase db = getWritableDatabase(); db.beginTransaction();
        try {
            for(JSONObject x: rows) {
                int id = x.getInt("id");
                ContentValues cv=new ContentValues();
                cv.put("id",id);cv.put("code",x.optString("reference"));
                cv.put("name",x.optString("designation"));cv.put("body",x.toString());
                put(db,"items",cv);
                db.delete("barcodes","item_id=?",new String[]{String.valueOf(id)});
                JSONArray codes = x.optJSONArray("barcodes");
                if(codes!=null)for(int i=0;i<codes.length();i++){
                    String code=codes.getJSONObject(i).optString("value");
                    if(!code.isEmpty()){
                        ContentValues bc=new ContentValues();
                        bc.put("value",code);bc.put("item_id",id);put(db,"barcodes",bc);
                    }
                }
            }
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
    }
    public synchronized void putWarehouses(List<JSONObject> rows) throws Exception {
        SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try {
            for(JSONObject x:rows){
                ContentValues cv=new ContentValues();cv.put("id",x.getInt("id"));
                cv.put("code",x.optString("code"));cv.put("body",x.toString());put(db,"warehouses",cv);
            }
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
    }
    public synchronized void putControls(List<JSONObject> rows) throws Exception {
        SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try{
            for(JSONObject x:rows){ContentValues cv=new ContentValues();
                cv.put("id",x.getInt("id"));cv.put("equipment_id",x.optInt("equipment"));
                cv.put("body",x.toString());put(db,"controls",cv);}
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
    }

    public synchronized void putMovements(List<JSONObject> rows) throws Exception {
        SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try {
            db.delete("movements",null,null);
            for(JSONObject x:rows){
                ContentValues cv=new ContentValues();
                cv.put("id",x.getInt("id"));
                cv.put("item_id",x.optInt("item"));
                if(!x.isNull("equipment"))cv.put("equipment_id",x.optInt("equipment"));
                cv.put("body",x.toString());
                put(db,"movements",cv);
            }
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
    }

    public synchronized List<JSONObject> movementHistory(int itemId) {
        List<JSONObject> result=new ArrayList<>();
        try(Cursor c=getReadableDatabase().rawQuery(
            "SELECT body FROM movements WHERE item_id=? ORDER BY id DESC LIMIT 25",
            new String[]{String.valueOf(itemId)})){
            while(c.moveToNext())result.add(new JSONObject(c.getString(0)));
        }catch(Exception ignored){}
        return result;
    }

    public synchronized void putMaintenance(List<JSONObject> rows)throws Exception {
        SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try{
            db.delete("maintenance",null,null);
            for(JSONObject x:rows){
                ContentValues cv=new ContentValues();
                cv.put("id",x.getInt("id"));cv.put("equipment_id",x.getInt("equipment"));
                cv.put("body",x.toString());put(db,"maintenance",cv);
            }
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
    }

    public synchronized List<JSONObject> maintenanceHistory(int equipmentId){
        List<JSONObject> result=new ArrayList<>();
        try(Cursor c=getReadableDatabase().rawQuery(
            "SELECT body FROM maintenance WHERE equipment_id=? ORDER BY id DESC LIMIT 25",
            new String[]{String.valueOf(equipmentId)})){
            while(c.moveToNext())result.add(new JSONObject(c.getString(0)));
        }catch(Exception ignored){}
        return result;
    }

    public synchronized void putTemplates(JSONObject templates) {
        ContentValues cv=new ContentValues();
        cv.put("name","vgp_templates");cv.put("body",templates.toString());
        put(getWritableDatabase(),"metadata",cv);
    }
    public synchronized void putEquipmentDocuments(int equipmentId,JSONObject response){
        ContentValues cv=new ContentValues();
        cv.put("name","documents_"+equipmentId);
        cv.put("body",response.toString());
        put(getWritableDatabase(),"metadata",cv);
    }
    public synchronized JSONObject getEquipmentDocuments(int equipmentId){
        return find("SELECT body FROM metadata WHERE name=?","documents_"+equipmentId);
    }
    public synchronized JSONObject getVgpDraft(int equipmentId) {
        return find("SELECT body FROM metadata WHERE name=?", "vgp_draft_" + equipmentId);
    }

    public synchronized void putVgpDraft(int equipmentId, JSONObject draft) {
        ContentValues values = new ContentValues();
        values.put("name", "vgp_draft_" + equipmentId);
        values.put("body", draft.toString());
        getWritableDatabase().insertWithOnConflict("metadata", null, values, SQLiteDatabase.CONFLICT_REPLACE);
    }

    public synchronized void removeVgpDraft(int equipmentId) {
        getWritableDatabase().delete("metadata", "name=?", new String[]{"vgp_draft_" + equipmentId});
    }

    public synchronized void enqueueVgp(int equipmentId, JSONObject payload) {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            enqueue("control.record", payload);
            removeVgpDraft(equipmentId);
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    public synchronized JSONObject getTemplates() {
        return find("SELECT body FROM metadata WHERE name=?","vgp_templates");
    }

    public synchronized JSONObject findEquipment(String query) {
        return find("SELECT body FROM equipment WHERE qr=? OR UPPER(code)=UPPER(?) LIMIT 1",query,query);
    }
    public synchronized JSONObject findItem(String query) {
        JSONObject item=find("SELECT body FROM items WHERE UPPER(code)=UPPER(?) LIMIT 1",query);
        if(item!=null)return item;
        return find("SELECT items.body FROM items JOIN barcodes ON items.id=barcodes.item_id WHERE barcodes.value=? LIMIT 1",query);
    }
    public synchronized JSONObject findEquipmentId(int id) {
        return find("SELECT body FROM equipment WHERE id=?",String.valueOf(id));
    }
    private JSONObject find(String query,String... args) {
        try(Cursor c=getReadableDatabase().rawQuery(query,args)){
            if(c.moveToFirst())return new JSONObject(c.getString(0));
        }catch(Exception ignored){}
        return null;
    }
    public synchronized List<JSONObject> list(String table,int limit) {
        if(!table.equals("equipment")&&!table.equals("items")&&!table.equals("warehouses"))throw new IllegalArgumentException();
        List<JSONObject> result=new ArrayList<>();
        try(Cursor c=getReadableDatabase().rawQuery("SELECT body FROM "+table+" ORDER BY code LIMIT "+limit,null)){
            while(c.moveToNext())result.add(new JSONObject(c.getString(0)));
        }catch(Exception ignored){}
        return result;
    }
    /**
     * Catalogue local pagine : ouvert sans filtre au depart, recherche rapide par
     * reference, designation, immatriculation, numero de serie et codes-barres.
     * Les parametres SQL sont lies, jamais concatenes a partir de la saisie.
     */
    public synchronized List<JSONObject> searchCatalog(boolean equipment, String term, int limit, int offset){
        String table=equipment?"equipment":"items";
        String raw=term==null?"":term.trim();
        int safeLimit=Math.max(1,Math.min(limit,60));
        int safeOffset=Math.max(0,offset);
        String sql="SELECT t.body FROM "+table+" t";
        List<String> args=new ArrayList<>();
        if(!raw.isEmpty()){
            // Echappe les caracteres speciaux LIKE pour la recherche litterale.
            String pattern="%"+raw.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")+"%";
            sql+=" WHERE (t.code LIKE ? ESCAPE '\\' OR t.name LIKE ? ESCAPE '\\'"+
                 " OR t.body LIKE ? ESCAPE '\\'";
            args.add(pattern);args.add(pattern);args.add(pattern);
            if(!equipment){
                sql+=" OR EXISTS (SELECT 1 FROM barcodes b WHERE b.item_id=t.id"+
                     " AND b.value LIKE ? ESCAPE '\\')";
                args.add(pattern);
            }
            sql+=")";
        }
        sql+=" ORDER BY t.code COLLATE NOCASE LIMIT ? OFFSET ?";
        args.add(String.valueOf(safeLimit));args.add(String.valueOf(safeOffset));
        List<JSONObject> result=new ArrayList<>();
        try(Cursor c=getReadableDatabase().rawQuery(sql,args.toArray(new String[0]))){
            while(c.moveToNext())result.add(new JSONObject(c.getString(0)));
        }catch(Exception e){
            android.util.Log.e("CourtoisLocalStore","Recherche catalogue impossible",e);
        }
        return result;
    }

    public synchronized int count(String table){
        if(!table.equals("equipment")&&!table.equals("items")&&!table.equals("pending"))throw new IllegalArgumentException();
        try(Cursor c=getReadableDatabase().rawQuery("SELECT COUNT(*) FROM "+table,null)){return c.moveToFirst()?c.getInt(0):0;}
    }
    public synchronized String enqueue(String kind, JSONObject payload){
        return enqueue(kind,payload,"");
    }
    public synchronized String enqueue(String kind, JSONObject payload,String attachmentPath){
        String id=UUID.randomUUID().toString();
        ContentValues cv=new ContentValues();cv.put("uuid",id);cv.put("kind",kind);
        cv.put("payload",payload.toString());cv.put("attachment_path",attachmentPath);
        getWritableDatabase().insertOrThrow("pending",null,cv);
        return id;
    }
    public synchronized List<JSONObject> pending(){
        List<JSONObject> rows=new ArrayList<>();
        try(Cursor c=getReadableDatabase().rawQuery("SELECT uuid,kind,payload,last_error,attachment_path FROM pending ORDER BY rowid",null)){
            while(c.moveToNext()){
                JSONObject x=new JSONObject();x.put("operation_id",c.getString(0));
                x.put("kind",c.getString(1));x.put("payload",new JSONObject(c.getString(2)));
                x.put("last_error",c.getString(3));x.put("attachment_path",c.getString(4));rows.add(x);
            }
        }catch(Exception ignored){}
        return rows;
    }
    public synchronized List<JSONObject> pendingMaintenance(int equipmentId){
        List<JSONObject> result=new ArrayList<>();
        for(JSONObject op:pending()){
            if("maintenance.record".equals(op.optString("kind"))){
                JSONObject payload=op.optJSONObject("payload");
                if(payload!=null && payload.optInt("equipment_id")==equipmentId)result.add(payload);
            }
        }
        return result;
    }

    public synchronized void done(String uuid){getWritableDatabase().delete("pending","uuid=?",new String[]{uuid});}
    public synchronized void failed(String uuid,String reason){
        ContentValues cv=new ContentValues();cv.put("last_error",reason);
        getWritableDatabase().update("pending",cv,"uuid=?",new String[]{uuid});
    }
    public synchronized void clearInventory() {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            for (String table : new String[]{"items", "barcodes", "warehouses", "movements"}) {
                db.delete(table, null, null);
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    public synchronized boolean hasVgpDrafts() {
        try (Cursor cursor = getReadableDatabase().rawQuery(
                "SELECT 1 FROM metadata WHERE name GLOB 'vgp_draft_*' LIMIT 1", null)) {
            return cursor.moveToFirst();
        }
    }

    public synchronized void clearCache(){
        SQLiteDatabase db=getWritableDatabase();
        db.beginTransaction();
        try {
            for (String table : new String[]{"equipment", "items", "barcodes", "warehouses", "controls",
                    "movements", "metadata", "maintenance"}) {
                db.delete(table, null, null);
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }
}
