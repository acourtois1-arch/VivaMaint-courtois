package fr.courtois.terrain;

import android.content.Context;
import org.json.JSONObject;

/** Cache des droits d'affichage, jamais une autorisation de securite (serveur souverain). */
public final class PermissionsStore {
    private PermissionsStore(){}
    public static void save(Context context, JSONObject profile){
        JSONObject caps=profile.optJSONObject("permissions");
        if(caps==null)return;
        JSONObject workspace = profile.optJSONObject("workspace");
        context.getSharedPreferences("terrain",Context.MODE_PRIVATE).edit()
                .putString("workspace", workspace == null ? "" : workspace.toString())
                .putBoolean("inventory_view", caps.optBoolean("inventory_view", true))
                .putBoolean("inventory_manage",caps.optBoolean("inventory_manage",false))
                .putBoolean("stock_move",caps.optBoolean("stock_move",false))
                .putBoolean("maintenance_record",caps.optBoolean("maintenance_record",false))
                .putBoolean("assets_view",caps.optBoolean("assets_view",false))
                .putBoolean("assets_manage",caps.optBoolean("assets_manage",true))
                .putBoolean("meters_record", caps.optBoolean("meters_record", true))
                .putBoolean("requests_create", caps.optBoolean("requests_create", true))
                .apply();
    }
    public static JSONObject workspace(Context context) {
        try {
            return new JSONObject(context.getSharedPreferences("terrain", Context.MODE_PRIVATE)
                    .getString("workspace", "{}"));
        } catch (org.json.JSONException ignored) {
            return new JSONObject();
        }
    }

    public static boolean can(Context context,String permission){
        if(SecureToken.read(context).isEmpty())return false;
        return context.getSharedPreferences("terrain",Context.MODE_PRIVATE)
                .getBoolean(permission,false);
    }
    public static void clear(Context context){
        context.getSharedPreferences("terrain",Context.MODE_PRIVATE).edit()
                .remove("workspace").remove("inventory_view").remove("inventory_manage").remove("stock_move")
                .remove("maintenance_record").remove("assets_view").remove("assets_manage")
                .remove("meters_record").remove("requests_create").apply();
    }
}
