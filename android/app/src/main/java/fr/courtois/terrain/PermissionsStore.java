package fr.courtois.terrain;

import android.content.Context;
import org.json.JSONObject;

/** Cache des droits d'affichage, jamais une autorisation de securite (serveur souverain). */
public final class PermissionsStore {
    private PermissionsStore(){}
    public static void save(Context context, JSONObject profile){
        JSONObject caps=profile.optJSONObject("permissions");
        if(caps==null)return;
        context.getSharedPreferences("terrain",Context.MODE_PRIVATE).edit()
                .putBoolean("inventory_manage",caps.optBoolean("inventory_manage",false))
                .putBoolean("stock_move",caps.optBoolean("stock_move",false))
                .putBoolean("maintenance_record",caps.optBoolean("maintenance_record",false))
                .putBoolean("assets_view",caps.optBoolean("assets_view",false))
                .apply();
    }
    public static boolean can(Context context,String permission){
        if(SecureToken.read(context).isEmpty())return false;
        return context.getSharedPreferences("terrain",Context.MODE_PRIVATE)
                .getBoolean(permission,false);
    }
    public static void clear(Context context){
        context.getSharedPreferences("terrain",Context.MODE_PRIVATE).edit()
                .remove("inventory_manage").remove("stock_move")
                .remove("maintenance_record").remove("assets_view").apply();
    }
}
