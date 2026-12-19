package fr.courtois.terrain;

import android.content.Context;
import androidx.annotation.NonNull;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.OneTimeWorkRequest;
import androidx.work.PeriodicWorkRequest;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import androidx.work.WorkManager;
import org.json.JSONObject;
import java.io.File;
import java.util.List;
import java.util.concurrent.TimeUnit;

/** Envoie la file locale avec des UUID stables, puis rafraichit le catalogue. */
public final class SyncWorker extends Worker {
    static final Object SESSION_LOCK = new Object();

    public SyncWorker(@NonNull Context context,@NonNull WorkerParameters parameters){super(context,parameters);}
    @NonNull @Override public Result doWork() {
        synchronized (SESSION_LOCK) {
            return syncSession();
        }
    }

    private Result syncSession() {
        Context context=getApplicationContext();
        if(SecureToken.read(context).isEmpty())return Result.success();
        LocalStore db=new LocalStore(context);
        try{
            for(JSONObject op:db.pending()){
                String id=op.getString("operation_id");
                String pdfPath=op.optString("attachment_path","");
                op.remove("last_error");
                op.remove("attachment_path");
                try{
                    JSONObject result=ApiClient.command(context,op);
                    if(!pdfPath.isEmpty()){
                        if(!"control.record".equals(op.getString("kind")))
                            throw new IllegalStateException("Piece jointe non autorisee pour cette operation.");
                        int controlId=result.getJSONObject("result").getInt("id");
                        ApiClient.uploadReport(context,controlId,new File(pdfPath));
                    }
                    db.done(id);
                    if(!pdfPath.isEmpty())new File(pdfPath).delete();
                }catch(ApiClient.ApiFailure failure){
                    db.failed(id,failure.getMessage());
                    if(failure.status==400 || failure.status==403 || failure.status==404 || failure.status==409){
                        // La commande reste recuperable jusqu'a correction par le technicien.
                        continue;
                    }
                    return Result.retry();
                }
            }
            JSONObject profile = ApiClient.getObject(context, "/api/v1/mobile/profile/");
            JSONObject permissions = profile.getJSONObject("permissions");
            boolean inventory = permissions.optBoolean("inventory_view", true);
            List<JSONObject> equipment=ApiClient.all(context,"/api/v1/equipements/");
            List<JSONObject> items = inventory ? ApiClient.all(context, "/api/v1/mobile/articles/") : java.util.Collections.emptyList();
            List<JSONObject> warehouses = inventory ? ApiClient.all(context, "/api/v1/mobile/magasins/") : java.util.Collections.emptyList();
            List<JSONObject> controls=ApiClient.all(context,"/api/v1/controles/");
            List<JSONObject> movements = inventory ? ApiClient.all(context, "/api/v1/mobile/mouvements/") : java.util.Collections.emptyList();
            JSONObject templates=ApiClient.getObject(context,"/api/v1/mobile/vgp-templates/");
            List<JSONObject> maintenance=ApiClient.all(context,"/api/v1/mobile/maintenance/");
            db.putEquipment(equipment);
            if (!inventory) db.clearInventory();
            db.putItems(items);
            db.putWarehouses(warehouses);
            db.putControls(controls);
            db.putMovements(movements);
            db.putTemplates(templates);
            db.putMaintenance(maintenance);
            PermissionsStore.save(context,profile);
            context.getSharedPreferences("terrain",Context.MODE_PRIVATE).edit()
                    .putLong("last_sync",System.currentTimeMillis()).apply();
            return Result.success();
        }catch(Exception e){return Result.retry();}
        finally{db.close();}
    }

    private static Constraints online(){
        return new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
    }
    public static void enqueue(Context context){
        OneTimeWorkRequest request=new OneTimeWorkRequest.Builder(SyncWorker.class)
                .setConstraints(online()).build();
        WorkManager.getInstance(context).enqueue(request);
    }
    public static void schedule(Context context){
        PeriodicWorkRequest periodic=new PeriodicWorkRequest.Builder(
                SyncWorker.class,15,TimeUnit.MINUTES).setConstraints(online()).build();
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                "courtois-periodic-sync",ExistingPeriodicWorkPolicy.KEEP,periodic);
        enqueue(context);
    }
}
