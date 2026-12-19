package fr.courtois.terrain;

import android.os.Bundle;
import android.app.DatePickerDialog;
import java.util.Calendar;
import java.util.function.Consumer;
import android.net.Uri;
import android.content.res.ColorStateList;
import androidx.core.content.FileProvider;
import androidx.activity.result.contract.ActivityResultContracts;
import java.io.File;
import java.util.Map;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.widget.ImageView;
import android.content.Intent;
import android.text.InputType;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.GridLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.activity.result.ActivityResultLauncher;
import com.journeyapps.barcodescanner.ScanContract;
import com.journeyapps.barcodescanner.ScanOptions;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.DateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Interface terrain sans acces direct a la DB distante. */
public class MainActivity extends AppCompatActivity {
    private final ExecutorService executor=Executors.newSingleThreadExecutor();
    private LocalStore db;
    private LinearLayout body;
    private TextView heading;
    private JSONObject selectedEquipment,selectedItem;
    private JSONObject stagedControl;
    private File cameraFile;
    private static volatile boolean switchingWorkspace;
    private JSONObject editedArticle;
    private EditText[] activeArticleFields;
    private final ActivityResultLauncher<ScanOptions> articleBarcodeScanner = registerForActivityResult(
            new ScanContract(), result -> {
                if (activeArticleFields != null && result.getContents() != null) {
                    activeArticleFields[7].setText(result.getContents().trim());
                }
            });
    private final ArrayList<File> capturedPages=new ArrayList<>();
    private final ActivityResultLauncher<ScanOptions> scanner=registerForActivityResult(
            new ScanContract(), result -> {
                if(result.getContents()!=null)openCode(result.getContents().trim());
            });

    private final ActivityResultLauncher<Uri> picture = registerForActivityResult(
            new ActivityResultContracts.TakePicture(), success -> {
                if(Boolean.TRUE.equals(success) && cameraFile!=null && cameraFile.length()>0){
                    capturedPages.add(cameraFile);
                    if(capturedPages.size()==1){
                        new AlertDialog.Builder(this).setTitle("Rapport de controle")
                                .setMessage("Ajouter la photographie de la deuxieme page ?")
                                .setPositiveButton("Deuxieme page",(d,w)->takeControlPhoto())
                                .setNegativeButton("Terminer le PDF",(d,w)->finishControlPdf()).show();
                    } else finishControlPdf();
                } else {
                    if(cameraFile!=null)cameraFile.delete();
                    new AlertDialog.Builder(this).setTitle("Photo annulee")
                            .setMessage("Enregistrer le controle sans photo du rapport ?")
                            .setPositiveButton("Sans photo",(d,w)->queueStagedControl(""))
                            .setNegativeButton("Reprendre",(d,w)->takeControlPhoto()).show();
                }
            });

    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        db=new LocalStore(this);
        if (switchingWorkspace) {
            showWorkspaceProgress();
            waitForWorkspaceSwitch();
            return;
        }
        showHome();
        if(!SecureToken.read(this).isEmpty())SyncWorker.schedule(this);
        if (b != null && b.containsKey("articleFields")) {
            try {
                String original = b.getString("editedArticle");
                articleEditor(original == null ? null : new JSONObject(original), b.getStringArray("articleFields"));
            } catch (org.json.JSONException e) {
                message("Le formulaire article n’a pas pu être restauré.");
            }
        }
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        if (activeArticleFields != null) {
            String[] values = new String[activeArticleFields.length];
            for (int i = 0; i < values.length; i++) values[i] = activeArticleFields[i].getText().toString();
            state.putStringArray("articleFields", values);
            if (editedArticle != null) state.putString("editedArticle", editedArticle.toString());
        }
        super.onSaveInstanceState(state);
    }

    private void page(String title){
        ScrollView scroll=new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(Color.rgb(244,247,251));
        body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);body.setPadding(28,26,28,40);
        SystemInsets.apply(scroll);
        scroll.addView(body);setContentView(scroll);
        LinearLayout banner=new LinearLayout(this);banner.setOrientation(LinearLayout.HORIZONTAL);
        banner.setGravity(android.view.Gravity.CENTER_VERTICAL);banner.setPadding(18,18,18,18);
        GradientDrawable bg=new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,
                new int[]{Color.rgb(8,45,87),Color.rgb(7,101,186)});
        bg.setCornerRadius(28);banner.setBackground(bg);
        ImageView emblem=new ImageView(this);
        emblem.setImageResource(R.drawable.courtois_icon);
        LinearLayout.LayoutParams iconParams=new LinearLayout.LayoutParams(76,76);
        iconParams.setMargins(0,0,20,0);banner.addView(emblem,iconParams);
        LinearLayout labels=new LinearLayout(this);labels.setOrientation(LinearLayout.VERTICAL);
        TextView kicker=new TextView(this);kicker.setText("COURTOIS TERRAIN  •  v"+BuildConfig.VERSION_NAME);
        kicker.setTextSize(11);kicker.setTextColor(Color.rgb(255,169,48));labels.addView(kicker);
        heading=new TextView(this);heading.setText(title);heading.setTextSize(24);
        heading.setTypeface(Typeface.DEFAULT,Typeface.BOLD);heading.setTextColor(Color.WHITE);
        labels.addView(heading);banner.addView(labels);
        LinearLayout.LayoutParams bannerParams=new LinearLayout.LayoutParams(-1,-2);
        bannerParams.setMargins(0,0,0,20);body.addView(banner,bannerParams);
        if (!switchingWorkspace && !SecureToken.read(this).isEmpty()) {
            JSONObject workspace = PermissionsStore.workspace(this);
            JSONObject current = workspace.optJSONObject("current");
            JSONArray choices = workspace.optJSONArray("choices");
            if (current != null) {
                String name = current.optString("name");
                if (choices != null && choices.length() > 1) {
                    button("Dossier · " + name + " ▾", () -> chooseWorkspace(current, choices));
                } else {
                    label("Dossier · " + name);
                }
            }
        }
    }

    private void chooseWorkspace(JSONObject current, JSONArray choices) {
        List<JSONObject> targets = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (int i = 0; i < choices.length(); i++) {
            JSONObject choice = choices.optJSONObject(i);
            if (choice == null || choice.optString("code").equals(current.optString("code"))) continue;
            targets.add(choice);
            String kind = choice.optString("kind");
            String category = "professional".equals(kind) ? "Pro" : "personal".equals(kind) ? "Perso" : "Client";
            names.add(choice.optString("name") + " · " + category);
        }
        new AlertDialog.Builder(this).setTitle("Changer de dossier")
                .setItems(names.toArray(new String[0]), (dialog, index) -> confirmWorkspace(targets.get(index)))
                .setNegativeButton("Annuler", null).show();
    }

    private void confirmWorkspace(JSONObject target) {
        LinearLayout form = new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.setPadding(dp(20), 0, dp(20), 0);
        EditText password = field(form, "Mot de passe Courtois Terrain", true);
        new AlertDialog.Builder(this).setTitle("Ouvrir " + target.optString("name"))
                .setView(form)
                .setPositiveButton("Ouvrir", (dialog, which) -> changeWorkspace(
                        target.optString("code"), password.getText().toString()))
                .setNegativeButton("Annuler", null).show();
    }

    private void showWorkspaceProgress() {
        page("Changement de dossier");
        label("Connexion au dossier sélectionné…");
    }

    private void waitForWorkspaceSwitch() {
        if (isFinishing() || isDestroyed()) return;
        if (switchingWorkspace) {
            body.postDelayed(this::waitForWorkspaceSwitch, 250);
        } else {
            showHome();
        }
    }

    private void checkWorkspaceSwitch() {
        if (db.count("pending") > 0) {
            throw new IllegalStateException("Synchronisez les saisies en attente avant de changer de dossier.");
        }
        if (db.hasVgpDrafts()) {
            throw new IllegalStateException("Terminez vos brouillons VGP avant de changer de dossier.");
        }
    }

    private void changeWorkspace(String code, String password) {
        if (switchingWorkspace) return;
        switchingWorkspace = true;
        showWorkspaceProgress();
        executor.execute(() -> {
            String error = null;
            boolean changed = false;
            try {
                synchronized (SyncWorker.SESSION_LOCK) {
                    checkWorkspaceSwitch();
                    JSONObject result = ApiClient.switchWorkspace(this, code, password);
                    String token = result.getString("token");
                    checkWorkspaceSwitch();
                    db.clearCache();
                    clearPrivateDocuments();
                    PermissionsStore.clear(this);
                    SecureToken.save(this, token);
                    PermissionsStore.save(this, result);
                    getSharedPreferences("terrain", MODE_PRIVATE).edit().remove("last_sync").apply();
                    changed = true;
                }
            } catch (Exception failure) {
                error = failure.getMessage();
            }
            boolean success = changed;
            String detail = error;
            runOnUiThread(() -> {
                switchingWorkspace = false;
                if (success) SyncWorker.schedule(this);
                if (isFinishing() || isDestroyed()) return;
                selectedEquipment = null;
                selectedItem = null;
                showHome();
                if (!success) message(detail == null ? "Impossible de changer de dossier." : detail);
            });
        });
    }
    private void label(String text){
        TextView t=new TextView(this);t.setText(text);t.setTextSize(15);
        t.setTextColor(Color.rgb(22,52,84));t.setPadding(18,14,18,14);
        GradientDrawable card=new GradientDrawable();card.setColor(Color.WHITE);
        card.setCornerRadius(16);card.setStroke(1,Color.rgb(221,231,242));
        t.setBackground(card);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.setMargins(0,0,0,9);body.addView(t,lp);
    }
    private void button(String text,Runnable action){
        Button b=new Button(this);b.setText(text);b.setAllCaps(false);
        b.setTextSize(15);b.setTextColor(Color.rgb(8,45,87));
        b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        GradientDrawable bg=new GradientDrawable();bg.setColor(Color.WHITE);
        bg.setStroke(dp(1),Color.rgb(197,215,234));bg.setCornerRadius(dp(15));
        b.setBackground(bg);b.setMinHeight(dp(52));b.setElevation(dp(2));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.setMargins(0,dp(4),0,dp(7));body.addView(b,lp);b.setOnClickListener(v->action.run());
    }
    private int dp(int px){return Math.round(px*getResources().getDisplayMetrics().density);}
    private void sectionTitle(String value){
        TextView t=new TextView(this);t.setText(value);t.setTextSize(18);
        t.setTextColor(Color.rgb(8,45,87));t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        t.setPadding(dp(3),dp(13),0,dp(9));body.addView(t);
    }
    private GridLayout grid(){
        GridLayout g=new GridLayout(this);g.setColumnCount(2);body.addView(g);
        return g;
    }
    private void tile(GridLayout grid,String glyph,String title,String description,Runnable click,boolean featured){
        LinearLayout surface=new LinearLayout(this);surface.setOrientation(LinearLayout.VERTICAL);
        surface.setPadding(dp(14),dp(16),dp(12),dp(14));surface.setMinimumHeight(dp(134));
        GradientDrawable shape=new GradientDrawable();
        shape.setColor(featured?Color.rgb(8,61,108):Color.WHITE);
        shape.setCornerRadius(dp(17));if(!featured)shape.setStroke(dp(1),Color.rgb(221,231,242));
        surface.setBackground(shape);surface.setElevation(dp(3));
        TextView symbol=new TextView(this);symbol.setText(glyph);symbol.setTextSize(27);
        symbol.setTextColor(featured?Color.rgb(255,172,46):Color.rgb(7,101,186));surface.addView(symbol);
        TextView heading=new TextView(this);heading.setText(title);heading.setTextSize(16);
        heading.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        heading.setTextColor(featured?Color.WHITE:Color.rgb(8,45,87));
        heading.setPadding(0,dp(6),0,dp(4));surface.addView(heading);
        TextView hint=new TextView(this);hint.setText(description);hint.setTextSize(12);
        hint.setTextColor(featured?Color.rgb(214,231,250):Color.rgb(86,106,131));surface.addView(hint);
        GridLayout.LayoutParams params=new GridLayout.LayoutParams(
            GridLayout.spec(GridLayout.UNDEFINED),GridLayout.spec(GridLayout.UNDEFINED,1f));
        params.width=0;params.height=-2;params.setMargins(dp(4),dp(4),dp(4),dp(5));
        grid.addView(surface,params);
        surface.setClickable(true);surface.setFocusable(true);surface.setOnClickListener(v->click.run());
    }
    private EditText field(LinearLayout layout,String hint,boolean secret){
        EditText e=new EditText(this);e.setHint(hint);
        if(secret)e.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        e.setTextSize(15);
        e.setPadding(dp(13),dp(10),dp(12),dp(10));
        e.setMinimumHeight(dp(52));
        GradientDrawable shape=new GradientDrawable();
        shape.setColor(Color.WHITE);
        shape.setCornerRadius(dp(12));
        shape.setStroke(dp(1),Color.rgb(197,215,234));
        e.setBackground(shape);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.setMargins(0,dp(5),0,dp(8));
        layout.addView(e,lp);
        return e;
    }
    private void message(String text){Toast.makeText(this,text,Toast.LENGTH_LONG).show();}
    private void background(Checked task,Runnable success){
        executor.execute(()->{
            try{task.run();runOnUiThread(()->{if(success!=null)success.run();});}
            catch(Exception e){runOnUiThread(()->message("Erreur : "+e.getMessage()));}
        });
    }
    private interface Checked{void run()throws Exception;}
    private String labelOf(JSONObject x, boolean equipment){
        return x.optString(equipment?"code":"reference")+" - "+x.optString("designation");
    }
    private void showHome(){
        page("Tableau de bord");
        long last=getSharedPreferences("terrain",MODE_PRIVATE).getLong("last_sync",0);
        boolean connected=!SecureToken.read(this).isEmpty();
        label(connected?db.count("equipment")+" machines • "+db.count("items")+" articles • "+
              db.count("pending")+" en attente":"Hors connexion / deconnecte • consultation du cache");
        sectionTitle("Actions rapides");
        GridLayout actions=grid();
        tile(actions,"▣","Scanner","QR machine ou code-barres",this::scan,true);
        tile(actions,"⚙","Machines","Parc et maintenance",()->catalog(true),false);
        if (PermissionsStore.can(this, "inventory_view")) {
            tile(actions,"▤","Articles","Catalogue et magasin",()->catalog(false),false);
        }
        if(PermissionsStore.can(this,"inventory_manage"))
            tile(actions,"＋","Nouvel article","Creer une reference",()->articleEditor(null),false);
        sectionTitle("Suivi et connexion");
        GridLayout tools=grid();
        tile(tools,"↻","Synchroniser","Envoyer et recevoir",()->{
            SyncWorker.enqueue(this);message("Synchronisation programmee");
        },false);
        tile(tools,"◷","En attente",db.count("pending")+" operations locales",this::queue,false);
        tile(tools,"⚙","Parametres","Serveur et compte",this::settingsPage,false);
        tile(tools,"ⓘ","Derniere synchro",last==0?"Jamais":
              DateFormat.getDateTimeInstance(DateFormat.SHORT,DateFormat.SHORT).format(new Date(last)),
              this::settingsPage,false);
    }

    private void settingsPage(){
        page("Parametres");
        sectionTitle("Connexion au serveur");
        label("Serveur HTTPS : "+ApiClient.getBase(this));
        label("Session : "+(SecureToken.read(this).isEmpty()?"Non connecte":"Connecte"));
        button("Modifier l'adresse du serveur",this::serverSettings);
        if(SecureToken.read(this).isEmpty())button("Se connecter",this::login);
        else button("Se deconnecter",this::logout);
        sectionTitle("Synchronisation");
        long last=getSharedPreferences("terrain",MODE_PRIVATE).getLong("last_sync",0);
        label("Derniere synchro : "+(last==0?"Jamais":DateFormat.getDateTimeInstance().format(new Date(last))));
        label(db.count("pending")+" operations en attente sur ce telephone");
        button("Synchroniser maintenant",()->{
            SyncWorker.enqueue(this);message("Synchronisation programmee");
        });
        button("Voir la file d'attente",this::queue);
        sectionTitle("Application");
        label("Courtois Terrain v"+BuildConfig.VERSION_NAME+" • HTTPS uniquement • mode hors connexion");
        button("Retour au tableau de bord",this::showHome);
    }
    private void serverSettings(){
        EditText url = new EditText(this);
        url.setSingleLine(true);
        url.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        url.setText(ApiClient.getBase(this));
        new AlertDialog.Builder(this).setTitle("Serveur Courtois Terrain (HTTPS)")
                .setMessage("Adresse du serveur, par exemple https://gmao.exemple.fr ou https://serveur.exemple.fr:8443. Le certificat HTTPS doit etre valide.")
                .setView(url)
                .setPositiveButton("Enregistrer",(d,w)->{
                    try {
                        String newBase=ApiClient.normalizeBase(url.getText().toString());
                        String oldBase=ApiClient.getBase(this);
                        if(newBase.equals(oldBase)){message("Adresse deja configuree.");return;}
                        if(db.count("pending")>0){
                            message("Synchronisez les operations en attente avant de changer de serveur.");
                            return;
                        }
                        if(!SecureToken.read(this).isEmpty()){
                            message("Deconnectez-vous avant de changer de serveur.");
                            return;
                        }
                        db.clearCache();
                        clearPrivateDocuments();
                        ApiClient.setBase(this,newBase);
                        getSharedPreferences("terrain",MODE_PRIVATE).edit().remove("last_sync").apply();
                        showHome();
                    }catch(Exception error){message("Adresse invalide : "+error.getMessage());}
                })
                .setNegativeButton("Annuler",null).show();
    }

    private void login(){
        LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);form.setPadding(22,0,22,0);
        EditText username=field(form,"Identifiant Courtois Terrain",false);
        EditText password=field(form,"Mot de passe",true);
        new AlertDialog.Builder(this).setTitle("Connexion Courtois Terrain").setView(form)
                .setPositiveButton("Connexion",(d,w)->background(()->{
                    synchronized (SyncWorker.SESSION_LOCK) {
                        JSONObject result=ApiClient.login(this,username.getText().toString().trim(),password.getText().toString());
                        SecureToken.save(this,result.getString("token"));
                        PermissionsStore.save(this,result);
                    }
                },()->{SyncWorker.schedule(this);showHome();}))
                .setNegativeButton("Annuler",null).show();
    }
    private void logout(){
        if(db.count("pending")>0){message("Synchronisez ou corrigez les operations en attente avant de vous deconnecter.");return;}
        new AlertDialog.Builder(this).setTitle("Deconnexion")
                .setMessage("Effacer les fiches locales et revoquer l'acces de ce telephone ?")
                .setPositiveButton("Deconnecter",(d,w)->background(()->{
                    synchronized (SyncWorker.SESSION_LOCK) {
                        try{ApiClient.logout(this);}catch(Exception ignored){}
                        SecureToken.clear(this);PermissionsStore.clear(this);db.clearCache();
                        clearPrivateDocuments();
                    }
                },this::showHome))
                .setNegativeButton("Annuler",null).show();
    }
    private void scan() {
        scanner.launch(portraitScan("Cadrez le QR code ou le code-barres horizontal"));
    }

    private ScanOptions portraitScan(String prompt) {
        ScanOptions options = new ScanOptions();
        options.setCaptureActivity(PortraitCaptureActivity.class);
        options.setOrientationLocked(false);
        options.setPrompt(prompt);
        options.setBeepEnabled(false);
        return options;
    }
    private void openCode(String code){
        JSONObject x=db.findEquipment(code);
        if(x==null&&code.contains("/q/")){
            String token=code.substring(code.lastIndexOf("/q/")+3).replace("/","");
            x=db.findEquipment(token);
        }
        if(x!=null){selectedEquipment=x;equipmentPage();return;}
        x=db.findItem(code);
        if(x!=null){selectedItem=x;itemPage();return;}
        message("Code inconnu dans le cache. Synchronisez le catalogue.");
    }
    /** Ouvre directement la liste complete ; filtre localement au fil de la frappe. */
    private void catalog(boolean equipment){
        page(equipment?"Machines et engins":"Articles et magasin");
        sectionTitle(equipment?"Parc materiel":"Catalogue articles");

        EditText searchField=new EditText(this);
        searchField.setSingleLine(true);
        searchField.setTextSize(16);
        searchField.setHint(equipment?"Rechercher : nom, code, immatriculation...":
                                      "Rechercher : article, reference, code-barres...");
        searchField.setInputType(InputType.TYPE_CLASS_TEXT);
        searchField.setPadding(dp(18),dp(13),dp(18),dp(13));
        GradientDrawable searchBg=new GradientDrawable();
        searchBg.setColor(Color.WHITE);
        searchBg.setCornerRadius(dp(18));
        searchBg.setStroke(dp(1),Color.rgb(197,215,234));
        searchField.setBackground(searchBg);
        LinearLayout.LayoutParams searchParams=new LinearLayout.LayoutParams(-1,-2);
        searchParams.setMargins(0,dp(4),0,dp(12));
        body.addView(searchField,searchParams);

        TextView summary=new TextView(this);
        summary.setTextSize(13);summary.setTextColor(Color.rgb(89,108,130));
        summary.setPadding(dp(5),dp(2),dp(5),dp(9));
        body.addView(summary);

        LinearLayout results=new LinearLayout(this);
        results.setOrientation(LinearLayout.VERTICAL);
        body.addView(results);
        Button more=new Button(this);
        more.setText("Afficher les suivants");
        more.setAllCaps(false);
        more.setTextColor(Color.rgb(8,45,87));
        body.addView(more);
        final int[] offset={0};
        final String[] currentTerm={""};
        Runnable refresh=()->{
            offset[0]=0;
            results.removeAllViews();
            currentTerm[0]=searchField.getText().toString().trim();
            appendCatalogPage(equipment,currentTerm[0],results,summary,more,offset);
        };
        searchField.addTextChangedListener(new TextWatcher(){
            @Override public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            @Override public void onTextChanged(CharSequence s,int start,int before,int count){}
            @Override public void afterTextChanged(Editable s){refresh.run();}
        });
        more.setOnClickListener(v->appendCatalogPage(
                equipment,currentTerm[0],results,summary,more,offset));
        refresh.run();
        button("Retour au tableau de bord",this::showHome);
    }

    private void appendCatalogPage(boolean equipment,String term,LinearLayout container,
                                   TextView summary,Button more,int[] offset){
        final int PAGE_SIZE=40;
        List<JSONObject> rows=db.searchCatalog(equipment,term,PAGE_SIZE,offset[0]);
        for(JSONObject data:rows){
            LinearLayout card=new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setPadding(dp(17),dp(13),dp(15),dp(12));
            GradientDrawable shape=new GradientDrawable();
            shape.setColor(Color.WHITE);
            shape.setCornerRadius(dp(14));
            shape.setStroke(dp(1),Color.rgb(222,231,242));
            card.setBackground(shape);
            LinearLayout.LayoutParams params=new LinearLayout.LayoutParams(-1,-2);
            params.setMargins(0,0,0,dp(8));
            container.addView(card,params);

            TextView primary=new TextView(this);
            primary.setText(data.optString(equipment?"code":"reference","")+"  •  "+
                            data.optString("designation",""));
            primary.setTextSize(15);
            primary.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
            primary.setTextColor(Color.rgb(8,45,87));
            card.addView(primary);
            TextView secondary=new TextView(this);
            if(equipment){
                String plate=data.optString("registration_plate","");
                String kind=data.optString("asset_kind","");
                secondary.setText((plate.isEmpty()?"":plate+"  •  ")+kind);
            }else{
                JSONArray stocks=data.optJSONArray("stock_levels");
                double total=0;
                if(stocks!=null)for(int i=0;i<stocks.length();i++)
                    total+=stocks.optJSONObject(i).optDouble("quantity",0);
                secondary.setText("Stock : "+String.format(java.util.Locale.FRANCE,"%.2f",total)+
                                  "  •  Unite : "+data.optString("unit","u"));
            }
            secondary.setTextSize(12);
            secondary.setTextColor(Color.rgb(94,112,133));
            secondary.setPadding(0,dp(4),0,0);
            card.addView(secondary);
            card.setClickable(true);card.setFocusable(true);
            card.setOnClickListener(v->{
                if(equipment){selectedEquipment=data;equipmentPage();}
                else{selectedItem=data;itemPage();}
            });
        }
        offset[0]+=rows.size();
        summary.setText(term.isEmpty()?
                "Catalogue local : "+db.count(equipment?"equipment":"items")+" fiches":
                offset[0]+" resultat(s) affiches pour « "+term+" »");
        if(rows.isEmpty()&&offset[0]==0){
            TextView empty=new TextView(this);
            empty.setText(term.isEmpty()?"Aucune fiche en cache. Lancez une synchronisation.":
                                        "Aucun resultat. Essayez un autre code ou mot-cle.");
            empty.setTextSize(14);
            empty.setTextColor(Color.rgb(94,112,133));
            empty.setPadding(dp(8),dp(22),dp(8),dp(22));
            container.addView(empty);
        }
        more.setVisibility(rows.size()==PAGE_SIZE?View.VISIBLE:View.GONE);
    }

    private void equipmentPage(){
        final JSONObject eq=selectedEquipment;
        page("Equipement "+eq.optString("code"));
        label(eq.optString("designation"));
        label("Categorie : "+eq.optString("asset_kind")+" | Immatriculation : "+eq.optString("registration_plate"));
        label("N° serie : "+eq.optString("serial_number")+" | VIN : "+eq.optString("vin"));
        JSONArray meters=eq.optJSONArray("meters");
        if(meters!=null)for(int i=0;i<meters.length();i++){
            JSONObject m=meters.optJSONObject(i);if(m!=null)
                label("Compteur : "+m.optString("name")+" = "+m.optString("current_value")+" "+m.optString("unit"));
        }
        sectionTitle("Actions sur cette machine");
        GridLayout action=grid();
        if(PermissionsStore.can(this,"maintenance_record"))
            tile(action,"🔧","Maintenance","Vidange, filtre, piece...",()->maintenance(eq),true);
        if (PermissionsStore.can(this, "requests_create"))
            tile(action,"⚠","Déclarer une panne","Demande d'intervention",()->request(eq),false);
        if (meters != null && meters.length() > 0 && PermissionsStore.can(this, "meters_record"))
            tile(action,"◴","Compteur","Heures ou kilometres",()->meter(eq,meters),false);
        if (PermissionsStore.can(this, "assets_manage")) {
            tile(action,"✓","Réaliser une VGP","Grille et brouillon hors connexion",()->startVgp(eq),false);
            tile(action,"▤","CT / Autres contrôles","Saisir un contrôle ou joindre son rapport",()->control(eq),false);
        }
        tile(action,"▤","Documents","Notices et rapports de controle",()->equipmentDocuments(eq),false);
        sectionTitle("Historique des maintenances");
        for(JSONObject pending:db.pendingMaintenance(eq.optInt("id"))){
            label("◷ EN ATTENTE • "+pending.optString("performed_on")+" • "+
                  pending.optString("kind")+"\n"+pending.optString("description"));
        }
        List<JSONObject> log=db.maintenanceHistory(eq.optInt("id"));
        if(log.isEmpty())label("Aucune operation connue dans le cache. Synchronisez pour actualiser.");
        for(JSONObject line:log){
            label(line.optString("performed_on")+" • "+line.optString("kind_label")+"\n"+
                  line.optString("description")+
                  (line.optString("item_reference").isEmpty()?"":"\nPiece : "+
                  line.optString("item_reference")+" × "+line.optString("quantity"))+
                  (line.isNull("meter_value")?"":"\nCompteur : "+line.optString("meter_value")));
        }
        button("Retour aux machines",()->catalog(true));
        button("Accueil",this::showHome);
    }
    private DocumentFile localDocument(JSONObject row) {
        File dir = new File(getFilesDir(), "documents");
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("Dossier documents indisponible");
        }
        return new DocumentFile(dir, row.optString("kind"), row.optInt("id"),
                row.optString("filename"));
    }

    private void openLocalDocument(JSONObject row) {
        try {
            DocumentFile document = localDocument(row);
            document.prepareForOpening();
            File file = document.file;
            String mime = document.isPdf() ? "application/pdf"
                    : android.webkit.MimeTypeMap.getSingleton().getMimeTypeFromExtension(document.extension);
            if (mime == null) mime = "application/octet-stream";
            Uri uri=FileProvider.getUriForFile(this,getPackageName()+".fileprovider",file);
            Intent intent=new Intent(Intent.ACTION_VIEW);
            intent.setDataAndType(uri,mime);
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            intent.setClipData(android.content.ClipData.newUri(getContentResolver(),"Document Courtois",uri));
            startActivity(Intent.createChooser(intent,"Ouvrir le document"));
        }catch(android.content.ActivityNotFoundException e){
            message("Aucune application installee pour ouvrir ce format.");
        }catch(Exception e){message("Document : "+e.getMessage());}
    }

    private void documentAction(JSONObject row){
        DocumentFile document;
        try{document=localDocument(row);}catch(Exception e){message(e.getMessage());return;}
        if(document.isCached()){
            new AlertDialog.Builder(this).setTitle(row.optString("title"))
                .setItems(new String[]{"Consulter hors connexion","Re-telecharger la version serveur"},
                    (d,i)->{if(i==0)openLocalDocument(row);else downloadDocument(row);})
                .setNegativeButton("Annuler",null).show();
        }else downloadDocument(row);
    }

    private void downloadDocument(JSONObject row){
        background(()->{
            DocumentFile document=localDocument(row);
            ApiClient.downloadDocument(this,row.getString("url"),document.file,document.isPdf());
        },()->{message("Document disponible hors connexion");openLocalDocument(row);});
    }

    private void equipmentDocuments(JSONObject equipment){
        int equipmentId=equipment.optInt("id");
        page("Documents • "+equipment.optString("code"));
        label("Notices et rapports telecharges accessibles hors connexion.");
        JSONObject stored=db.getEquipmentDocuments(equipmentId);
        if(stored!=null)showEquipmentDocumentRows(stored,equipment);
        else label("Aucun index local. Actualisez en ligne pour recuperer les documents.");
        button("Actualiser la liste depuis le serveur",()->background(()->{
            try {
                JSONObject response=ApiClient.getObject(this,
                    "/api/v1/mobile/equipements/"+equipmentId+"/documents/");
                db.putEquipmentDocuments(equipmentId,response);
            } catch (ApiClient.ApiFailure failure) {
                if (failure.status != 404) throw failure;
                throw new IllegalStateException(
                    "Documents indisponibles pour cet équipement (HTTP 404). "
                    +"Vérifiez la version du serveur, puis actualisez le catalogue.", failure);
            }
        },()->equipmentDocuments(equipment)));
        button("Retour a la machine",()->{selectedEquipment=equipment;equipmentPage();});
    }

    private void showEquipmentDocumentRows(JSONObject listing,JSONObject equipment){
        JSONArray docs=listing.optJSONArray("results");
        if(docs==null||docs.length()==0){
            label("Aucune notice ou rapport associe a cet equipement.");return;
        }
        sectionTitle(docs.length()+" document(s)");
        for(int i=0;i<docs.length();i++){
            JSONObject row=docs.optJSONObject(i);
            if(row==null)continue;
            boolean saved;
            try{saved=localDocument(row).isCached();}catch(Exception e){saved=false;}
            String prefix=saved?"✓ Disponible hors connexion":"↓ A telecharger";
            button(prefix+"  •  "+row.optString("title"),()->documentAction(row));
        }
    }

    private void clearPrivateDocuments(){
        File dir=new File(getFilesDir(),"documents");
        File[] files=dir.listFiles();
        if(files!=null)for(File file:files)if(file.isFile())file.delete();
    }

    private void itemPage(){
        JSONObject item=selectedItem;
        page("Article "+item.optString("reference"));
        label(item.optString("designation")+" | Unite : "+item.optString("unit"));
        JSONArray stock=item.optJSONArray("stock_levels");
        if(stock!=null)for(int i=0;i<stock.length();i++){
            JSONObject line=stock.optJSONObject(i);if(line!=null)label(
                line.optString("warehouse_name")+" : "+line.optString("quantity")+" - Casier "+line.optString("bin_location"));
        }
        sectionTitle("Operations de magasin");
        GridLayout actions=grid();
        if(PermissionsStore.can(this,"stock_move")){
            tile(actions,"↗","Sortie stock","Associer au materiel",()->stock(item,false),true);
            tile(actions,"↙","Entree stock","Reception fournisseur",()->stock(item,true),false);
        }
        sectionTitle("Fiche article");
        if(PermissionsStore.can(this,"inventory_manage")){
            GridLayout management=grid();
            tile(management,"✎","Modifier","Designation, prix, code...",()->articleEditor(item),false);
            tile(management,"⊘","Archiver","Retirer du catalogue",()->archiveArticle(item),false);
        }
        List<JSONObject> moves=db.movementHistory(item.optInt("id"));
        if(!moves.isEmpty())label("Historique des mouvements (derniere synchronisation)");
        for(JSONObject movement:moves){
            String date=movement.optString("moved_at");
            if(date.length()>10)date=date.substring(0,10);
            label(date+"   "+movement.optString("kind")+"   "+movement.optString("quantity")+
                    "   "+movement.optString("warehouse_code")+
                    (movement.isNull("equipment")?"":"  → "+movement.optString("equipment_code")));
        }
        button("Retour aux articles",()->catalog(false));
        button("Accueil",this::showHome);
    }
    private void selectCachedArticle(EditText target){
        LinearLayout wrapper=new LinearLayout(this);
        wrapper.setOrientation(LinearLayout.VERTICAL);
        wrapper.setPadding(dp(18),dp(10),dp(18),dp(10));
        EditText search=field(wrapper,"Rechercher un article / code-barres",false);
        LinearLayout matches=new LinearLayout(this);matches.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false);
        scroll.addView(matches);
        wrapper.addView(scroll,new LinearLayout.LayoutParams(-1,dp(300)));
        AlertDialog picker=new AlertDialog.Builder(this).setTitle("Choisir une piece")
            .setView(wrapper).setNegativeButton("Annuler",null).create();
        Runnable refresh=()->{
            matches.removeAllViews();
            List<JSONObject> items=db.searchCatalog(false,search.getText().toString(),35,0);
            if(items.isEmpty()){
                TextView empty=new TextView(this);empty.setText("Aucun article en cache");
                matches.addView(empty);
            }
            for(JSONObject item:items){
                Button row=new Button(this);
                row.setAllCaps(false);row.setText(labelOf(item,false));
                matches.addView(row);
                row.setOnClickListener(v->{
                    target.setText(item.optString("reference"));picker.dismiss();
                });
            }
        };
        search.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){}
            public void afterTextChanged(Editable s){refresh.run();}
        });
        picker.show();refresh.run();
    }

    private void chooseWarehouse(EditText target){
        List<JSONObject> warehouses=db.list("warehouses",1000);
        String[] names=new String[warehouses.size()];
        for(int i=0;i<names.length;i++)
            names[i]=warehouses.get(i).optString("code")+" - "+
                     warehouses.get(i).optString("name");
        new AlertDialog.Builder(this).setTitle("Magasin")
            .setItems(names,(d,i)->target.setText(warehouses.get(i).optString("code")))
            .setNegativeButton("Annuler",null).show();
    }

    private void chooseDate(EditText target){
        Calendar cal=Calendar.getInstance();
        try{
            String[] bits=target.getText().toString().split("-");
            if(bits.length==3)cal.set(Integer.parseInt(bits[0]),Integer.parseInt(bits[1])-1,Integer.parseInt(bits[2]));
        }catch(Exception ignored){}
        new DatePickerDialog(this,(picker,y,m,d)->target.setText(String.format(
                java.util.Locale.ROOT,"%04d-%02d-%02d",y,m+1,d)),
                cal.get(Calendar.YEAR),cal.get(Calendar.MONTH),cal.get(Calendar.DAY_OF_MONTH)).show();
    }

    private void chooseValue(EditText target,String title,String[] values){
        new AlertDialog.Builder(this).setTitle(title).setItems(values,(dialog,index)->target.setText(values[index]))
                .setNegativeButton("Annuler",null).show();
    }

    private String addMonths(String date,int months)throws Exception{
        String[] v=date.split("-");
        if(v.length!=3)throw new Exception("Date de verification invalide");
        Calendar cal=new java.util.GregorianCalendar();
        cal.setLenient(false);
        cal.set(Integer.parseInt(v[0]),Integer.parseInt(v[1])-1,Integer.parseInt(v[2]));
        int day=cal.get(Calendar.DAY_OF_MONTH);
        cal.set(Calendar.DAY_OF_MONTH,1);
        cal.add(Calendar.MONTH,months);
        day=Math.min(day,cal.getActualMaximum(Calendar.DAY_OF_MONTH));
        cal.set(Calendar.DAY_OF_MONTH,day);
        return String.format(java.util.Locale.ROOT,"%04d-%02d-%02d",cal.get(Calendar.YEAR),
                cal.get(Calendar.MONTH)+1,cal.get(Calendar.DAY_OF_MONTH));
    }

    private void form(String title,String[] names,boolean[] secret,FormSubmit submit){
        LinearLayout layout=new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);layout.setPadding(dp(20),dp(10),dp(20),dp(15));
        EditText[] fields=new EditText[names.length];
        for(int i=0;i<names.length;i++){
            TextView label=new TextView(this);
            label.setText(names[i]);
            label.setTextColor(Color.rgb(8,45,87));
            label.setTextSize(14);
            label.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
            label.setPadding(dp(1),dp(7),0,0);
            layout.addView(label);
            fields[i]=field(layout,"Toucher pour choisir / saisir",secret!=null&&secret[i]);
            final EditText fieldValue=fields[i];
            String name=names[i];
            if(name.startsWith("Date (") || name.startsWith("Date du controle")){
                fields[i].setText(new java.text.SimpleDateFormat("yyyy-MM-dd",java.util.Locale.FRANCE).format(new Date()));
                fields[i].setFocusable(false);fields[i].setOnClickListener(v->chooseDate(fieldValue));
            }else if(name.startsWith("Prochaine echeance manuelle")){
                fields[i].setFocusable(false);fields[i].setOnClickListener(v->chooseDate(fieldValue));
            }else if(name.startsWith("Reference de piece")){
                fields[i].setFocusable(false);fields[i].setOnClickListener(v->selectCachedArticle(fieldValue));
            }else if(name.equals("Code magasin")){
                fields[i].setFocusable(false);fields[i].setOnClickListener(v->chooseWarehouse(fieldValue));
            }else if(name.startsWith("Resultat du controle")){
                fields[i].setFocusable(false);
                fields[i].setOnClickListener(v->chooseValue(fieldValue,"Resultat",
                    new String[]{"Conforme","Avec observations","Non conforme"}));
            }else if(name.startsWith("Periodicite")){
                fields[i].setFocusable(false);
                fields[i].setOnClickListener(v->chooseValue(fieldValue,"Prochaine verification",
                    new String[]{"3 mois","6 mois","12 mois","24 mois","Manuelle"}));
            }
        }
        ScrollView scroll=new ScrollView(this);scroll.addView(layout);
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(title).setView(scroll)
                .setPositiveButton("Enregistrer",null).setNegativeButton("Annuler",null).create();
        dialog.setOnShowListener(unused->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            try{
                String[] values=new String[fields.length];
                for(int i=0;i<fields.length;i++)values[i]=fields[i].getText().toString().trim();
                submit.submit(values);
                dialog.dismiss();showHome();
            }catch(Exception e){message("Saisie invalide : "+e.getMessage());}
        }));
        dialog.show();
    }
    private interface FormSubmit{void submit(String[] fields)throws Exception;}
    private void maintenance(JSONObject eq){
        String[] types={"Vidange / lubrification","Remplacement de filtre","Changement de piece",
                        "Inspection / entretien","Reparation","Autre operation"};
        String[] codes={"oil","filter","part","inspection","repair","other"};
        boolean canStock=PermissionsStore.can(this,"stock_move");
        new AlertDialog.Builder(this).setTitle("Nouvelle maintenance • "+eq.optString("code"))
            .setItems(types,(dialog,selected)->form("Travaux realises",
                canStock?new String[]{"Date (AAAA-MM-JJ)","Description des travaux","Compteur (facultatif)",
                                      "Reference de piece (facultatif)","Quantite utilisee","Code magasin"}:
                         new String[]{"Date (AAAA-MM-JJ)","Description des travaux","Compteur (facultatif)"},
                null,values->{
                    if(!values[0].matches("\\d{4}-\\d{2}-\\d{2}"))
                        throw new Exception("Saisir une date AAAA-MM-JJ");
                    if(values[1].isEmpty())throw new Exception("Precisez les travaux realises");
                    JSONObject x=new JSONObject();
                    x.put("equipment_id",eq.getInt("id"));x.put("kind",codes[selected]);
                    x.put("performed_on",values[0]);x.put("description",values[1]);
                    if(!values[2].isEmpty())x.put("meter_value",values[2]);
                    if(canStock && !values[3].isEmpty()){
                        JSONObject item=db.findItem(values[3]);
                        if(item==null)throw new Exception("Article introuvable : "+values[3]);
                        JSONObject warehouse=null;
                        for(JSONObject w:db.list("warehouses",1000))
                            if(w.optString("code").equalsIgnoreCase(values[5])){warehouse=w;break;}
                        if(warehouse==null)throw new Exception("Code magasin inconnu");
                        if(values[4].isEmpty() || new java.math.BigDecimal(values[4])
                                .compareTo(java.math.BigDecimal.ZERO)<=0)
                            throw new Exception("Quantite de piece obligatoire et positive");
                        x.put("item_id",item.getInt("id"));x.put("warehouse_id",warehouse.getInt("id"));
                        x.put("quantity",values[4]);
                    }else if(canStock && (!values[4].isEmpty() || !values[5].isEmpty()))
                        throw new Exception("Indiquez une reference article pour consommer du stock");
                    db.enqueue("maintenance.record",x);SyncWorker.enqueue(this);
                    message("Maintenance enregistree en attente de synchronisation");
                }))
            .setNegativeButton("Annuler",null).show();
    }

    private void articleEditor(JSONObject original) {
        articleEditor(original, null);
    }

    private void articleEditor(JSONObject original, String[] restored){
        boolean editing=original!=null;
        String[] fields={"Reference","Designation","Marque","Unite : u / jeu / paire / boite / m / kg / l",
                         "Prix unitaire","Stock minimum","Stock maximum (facultatif)",
                         "Code-barres a ajouter (ancien conserve)","Notes"};
        LinearLayout layout=new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);layout.setPadding(dp(18),dp(8),dp(18),dp(8));
        EditText[] entries=new EditText[fields.length];
        for (int i = 0; i < fields.length; i++) {
            entries[i] = field(layout, fields[i], false);
            if (i == 7) {
                Button scanBarcode = new Button(this);
                scanBarcode.setText("Scanner le code-barres");
                scanBarcode.setAllCaps(false);
                scanBarcode.setOnClickListener(v -> {
                    ScanOptions options = portraitScan("Cadrez le code-barres horizontal de l’article");
                    options.setDesiredBarcodeFormats(ScanOptions.ONE_D_CODE_TYPES);
                    articleBarcodeScanner.launch(options);
                });
                layout.addView(scanBarcode);
            }
        }
        if (restored != null && restored.length == entries.length) {
            for (int i = 0; i < entries.length; i++) entries[i].setText(restored[i]);
        } else if(editing){
            JSONArray barcodes=original.optJSONArray("barcodes");
            String barcode=barcodes!=null && barcodes.length()>0?
                    barcodes.optJSONObject(0).optString("value"):"";
            String[] values={original.optString("reference"),original.optString("designation"),
                original.optString("brand"),original.optString("unit","u"),
                original.optString("unit_price","0"),original.optString("min_stock","0"),
                original.isNull("max_stock")?"":original.optString("max_stock"),barcode,
                original.optString("notes")};
            for(int i=0;i<entries.length;i++)entries[i].setText(values[i]);
        }else{
            entries[3].setText("u");entries[4].setText("0");entries[5].setText("0");
        }
        ScrollView scroll=new ScrollView(this);scroll.addView(layout);
        AlertDialog editor=new AlertDialog.Builder(this).setTitle(editing?"Modifier l'article":"Creer un article")
            .setView(scroll).setPositiveButton("Enregistrer",null)
            .setNegativeButton("Annuler",null).create();
        editor.setOnShowListener(unused->editor.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(buttonView->{
                try{
                    String[] v=new String[entries.length];
                    for(int i=0;i<entries.length;i++)v[i]=entries[i].getText().toString().trim();
                    if(v[0].isEmpty()||v[1].isEmpty())throw new Exception("Reference et designation obligatoires");
                    if(!java.util.Arrays.asList("u","jeu","paire","boite","m","kg","l").contains(v[3]))
                        throw new Exception("Unite non reconnue");
                    JSONObject x=new JSONObject();
                    x.put("reference",v[0].toUpperCase(java.util.Locale.ROOT));
                    x.put("designation",v[1]);x.put("brand",v[2]);x.put("unit",v[3]);
                    x.put("unit_price",v[4]);x.put("min_stock",v[5]);
                    if(!v[6].isEmpty())x.put("max_stock",v[6]);else x.put("max_stock",JSONObject.NULL);
                    x.put("barcode",v[7]);x.put("notes",v[8]);
                    if(editing){
                        x.put("item_id",original.getInt("id"));
                        x.put("expected_updated_at",original.getString("updated_at"));
                    }
                    db.enqueue(editing?"item.update":"item.create",x);SyncWorker.enqueue(this);
                    message(editing?"Modification en attente":"Creation d'article en attente");
                    editor.dismiss();showHome();
                }catch(Exception e){message("Fiche article : "+e.getMessage());}
            }));
        activeArticleFields = entries;
        editedArticle = original;
        editor.setOnDismissListener(dialog -> {
            activeArticleFields = null;
            editedArticle = null;
        });
        editor.show();
    }

    private void archiveArticle(JSONObject item){
        new AlertDialog.Builder(this).setTitle("Archiver "+item.optString("reference"))
            .setMessage("La fiche ne sera plus proposee dans le catalogue actif. L'historique sera conserve. Le serveur refuse l'archivage tant qu'il reste du stock.")
            .setPositiveButton("Archiver",(d,w)->{
                try{
                    JSONObject x=new JSONObject();x.put("item_id",item.getInt("id"));
                    x.put("expected_updated_at",item.getString("updated_at"));
                    db.enqueue("item.archive",x);SyncWorker.enqueue(this);
                    message("Archivage demande : en attente du serveur");showHome();
                }catch(Exception e){message("Erreur : "+e.getMessage());}
            }).setNegativeButton("Annuler",null).show();
    }

    private void request(JSONObject eq){
        form("Declaration de panne",new String[]{"Description de la panne","Priorite (1=urgente, 2=haute, 3=normale, 4=basse)"},
                null,values->{
                    if(values[0].isEmpty())throw new Exception("Description obligatoire");
                    int priority=values[1].isEmpty()?3:Integer.parseInt(values[1]);
                    if(priority<1||priority>4)throw new Exception("Priorite de 1 a 4");
                    JSONObject x=new JSONObject();x.put("equipment_id",eq.getInt("id"));
                    x.put("description",values[0]);x.put("priority",priority);x.put("production_stopped",false);
                    db.enqueue("request.create",x);SyncWorker.enqueue(this);
                    message("Panne enregistree localement");
                });
    }
    private void meter(JSONObject eq,JSONArray meters){
        String[] names=new String[meters.length()];
        for(int i=0;i<names.length;i++){JSONObject m=meters.optJSONObject(i);names[i]=m.optString("name")+" ("+m.optString("unit")+")";}
        new AlertDialog.Builder(this).setTitle("Compteur")
                .setItems(names,(d,which)->{
                    JSONObject m=meters.optJSONObject(which);
                    form("Releve de "+m.optString("name"),new String[]{"Valeur","Commentaire"},null,v->{
                        JSONObject x=new JSONObject();x.put("meter_id",m.getInt("id"));
                        x.put("value",v[0]);x.put("note",v[1]);
                        x.put("reading_at",new java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX",java.util.Locale.US).format(new Date()));
                        db.enqueue("meter.record",x);SyncWorker.enqueue(this);message("Releve en attente");
                    });
                }).show();
    }
    private void control(JSONObject eq){
        String[] kinds={"CT - Contrôle technique","Autre contrôle"};
        new AlertDialog.Builder(this).setTitle("Type de contrôle").setItems(kinds,(dialog,which)->{
            String kind=which==0?"ct":"other";
            form("Controle "+kinds[which],
                 new String[]{"Date (AAAA-MM-JJ)","Periodicite en mois (3 / 6 / 12 / 24)",
                              "Prochaine echeance manuelle (facultatif)","Resultat du controle",
                              "Organisme / verificateur","Reference du rapport","Observations"},
                 null,values->{
                String[] allowed={"Conforme","Avec observations","Non conforme"};
                String[] codes={"pass","observations","fail"};
                String result="";
                for(int i=0;i<allowed.length;i++)if(allowed[i].equals(values[3]))result=codes[i];
                if(result.isEmpty())throw new Exception("Choisissez le resultat dans le menu deroulant");
                if(!values[0].matches("\\d{4}-\\d{2}-\\d{2}"))
                    throw new Exception("Date requise au format AAAA-MM-JJ");
                JSONObject x=new JSONObject();
                x.put("equipment_id",eq.getInt("id"));x.put("kind",kind);
                x.put("performed_on",values[0]);x.put("result",result);
                x.put("inspector",values[4]);x.put("report_reference",values[5]);
                x.put("notes",values[6]);
                if(values[1].matches("(3|6|12|24) mois")){
                    int months=Integer.parseInt(values[1].split(" ")[0]);
                    x.put("interval_months",months);
                    x.put("next_due_on",addMonths(values[0],months));
                    message("Prochaine echeance calculee : "+x.getString("next_due_on"));
                }else if(!values[2].isEmpty()){
                    if(!values[2].matches("\\d{4}-\\d{2}-\\d{2}"))
                        throw new Exception("Echeance manuelle invalide");
                    x.put("next_due_on",values[2]);
                }else if(values[1].isEmpty() || values[1].equals("Manuelle")){
                    throw new Exception("Indiquez une date d'echeance manuelle ou choisissez 3, 6, 12 ou 24 mois");
                }
                if(kind.equals("ct"))askControlPhoto(x);
                else {db.enqueue("control.record",x);SyncWorker.enqueue(this);
                      message("Controle en attente de synchronisation");}
            });
        }).show();
    }

    private static final String[] VGP_STATES = {"S", "NS", "SO", "NV", "NA"};
    private static final String[] VGP_LABELS = {
        "Satisfaisant (S)", "Non satisfaisant (NS)", "Sans objet (SO)",
        "Non vérifié (NV)", "Non applicable (NA)",
    };

    private void startVgp(JSONObject equipment) {
        JSONObject templates = db.getTemplates();
        if (templates == null || templates.length() == 0) {
            message("Grilles VGP non téléchargées. Synchronisez le catalogue pour les obtenir.");
            return;
        }
        int equipmentId = equipment.optInt("id");
        JSONObject draft = db.getVgpDraft(equipmentId);
        if (draft != null) {
            String code = draft.optString("template_code");
            JSONObject template = templates.optJSONObject(code);
            if (template != null) {
                editVgpChecklist(equipment, template, draft, draft.optInt("section"));
                return;
            }
        }
        page("Choisir une grille VGP");
        label(labelOf(equipment, true));
        GridLayout choices = grid();
        ArrayList<String> codes = new ArrayList<>();
        templates.keys().forEachRemaining(codes::add);
        codes.sort(java.util.Comparator.comparing(code -> templates.optJSONObject(code).optString("title")));
        for (String code : codes) {
            JSONObject template = templates.optJSONObject(code);
            JSONArray items = template.optJSONArray("items");
            if (items == null || items.length() == 0) continue;
            tile(choices, "✓", template.optString("title"), items.length() + " points de contrôle", () -> {
                JSONObject newDraft = new JSONObject();
                setVgpValue(newDraft, "template_code", code);
                setVgpValue(newDraft, "checklist", new JSONObject());
                editVgpChecklist(equipment, template, newDraft, 0);
            }, false);
        }
        button("Retour au matériel", () -> showVgpEquipment(equipment));
    }

    private static void setVgpValue(JSONObject object, String key, Object value) {
        try {
            object.put(key, value);
        } catch (org.json.JSONException e) {
            throw new IllegalStateException(e);
        }
    }

    private void showVgpEquipment(JSONObject equipment) {
        selectedEquipment = equipment;
        equipmentPage();
    }

    private void editVgpChecklist(JSONObject equipment, JSONObject template, JSONObject draft, int section) {
        JSONArray items = template.optJSONArray("items");
        if (items == null || items.length() == 0) {
            message("Cette grille ne contient aucun point de contrôle.");
            return;
        }
        JSONObject answers = draft.optJSONObject("checklist");
        boolean dual = template.optBoolean("dual_state");
        ArrayList<List<JSONObject>> sections = new ArrayList<>();
        ArrayList<String> titles = new ArrayList<>();
        for (int i = 0; i < items.length(); i++) {
            JSONArray row = items.optJSONArray(i);
            String group = row.optString(2, "Points de contrôle");
            if (sections.isEmpty() || !group.equals(titles.get(titles.size() - 1))
                    || (group.equals("Points de contrôle") && sections.get(sections.size() - 1).size() == 5)) {
                titles.add(group);
                sections.add(new ArrayList<>());
            }
            String id = row.optString(0);
            JSONObject point = new JSONObject();
            setVgpValue(point, "id", id);
            setVgpValue(point, "label", row.optString(1));
            sections.get(sections.size() - 1).add(point);
        }

        int index = Math.max(0, Math.min(section, sections.size() - 1));
        int equipmentId = equipment.optInt("id");
        setVgpValue(draft, "section", index);
        db.putVgpDraft(equipmentId, draft);
        page("VGP · " + equipment.optString("code"));
        int filled = 0;
        for (List<JSONObject> group : sections) {
            for (JSONObject point : group) {
                if (vgpPointComplete(answers.optJSONObject(point.optString("id")), dual)) filled++;
            }
        }
        label(template.optString("title") + "\n" + filled + " / " + items.length() + " points renseignés");
        android.widget.ProgressBar progress = new android.widget.ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(items.length());
        progress.setProgress(filled);
        progress.setContentDescription(filled + " points renseignés sur " + items.length());
        body.addView(progress, new LinearLayout.LayoutParams(-1, dp(18)));
        sectionTitle("Section " + (index + 1) + " / " + sections.size() + " · " + titles.get(index));
        final ScrollView scroll = (ScrollView) body.getParent();
        Runnable refresh = () -> {
            int scrollY = scroll.getScrollY();
            editVgpChecklist(equipment, template, draft, index);
            ScrollView current = (ScrollView) body.getParent();
            current.post(() -> current.scrollTo(0, scrollY));
        };

        for (JSONObject point : sections.get(index)) {
            String id = point.optString("id");
            JSONObject entry = answers.optJSONObject(id);
            if (entry == null) {
                entry = new JSONObject();
                setVgpValue(answers, id, entry);
            }
            JSONObject answer = entry;
            sectionTitle(point.optString("label"));
            vgpStateButton(dual ? "État / présence" : "Résultat", "state", answer, refresh);
            if (dual) vgpStateButton("Essai de fonctionnement", "test_state", answer, refresh);
            String note = answer.optString("note");
            String noteLabel = dual && vgpHasAnomaly(answer) ? "Observation obligatoire" : "Ajouter une observation";
            button(note.isEmpty() ? noteLabel : "Observation · " + note, () -> {
                EditText observation = new EditText(this);
                observation.setHint("Observation sur ce point");
                observation.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(1000)});
                observation.setText(note);
                new AlertDialog.Builder(this).setTitle(point.optString("label")).setView(observation)
                    .setPositiveButton("Enregistrer", (dialog, which) -> {
                        setVgpValue(answer, "note", observation.getText().toString().trim());
                        refresh.run();
                    }).setNegativeButton("Annuler", null).show();
            });
        }
        if (index > 0) button("Section précédente", () -> editVgpChecklist(equipment, template, draft, index - 1));
        if (index + 1 < sections.size()) {
            button("Section suivante", () -> editVgpChecklist(equipment, template, draft, index + 1));
        }
        if (filled == items.length()) {
            button("Rédiger la conclusion", () -> concludeVgp(equipment, draft, items));
        } else if (index == sections.size() - 1) {
            button("Revenir au premier point à compléter", () -> {
                for (int i = 0; i < sections.size(); i++) {
                    for (JSONObject point : sections.get(i)) {
                        if (!vgpPointComplete(answers.optJSONObject(point.optString("id")), dual)) {
                            editVgpChecklist(equipment, template, draft, i);
                            return;
                        }
                    }
                }
            });
        }
        button("Quitter et conserver le brouillon", () -> showVgpEquipment(equipment));
        button("Abandonner ce brouillon", () -> new AlertDialog.Builder(this)
                .setTitle("Abandonner la VGP en cours ?")
                .setMessage("Les réponses de ce brouillon seront effacées.")
                .setPositiveButton("Abandonner", (dialog, which) -> {
                    db.removeVgpDraft(equipmentId);
                    showVgpEquipment(equipment);
                }).setNegativeButton("Reprendre", null).show());
    }

    private void vgpStateButton(String label, String key, JSONObject answer, Runnable refresh) {
        int selected = java.util.Arrays.asList(VGP_STATES).indexOf(answer.optString(key));
        button(label + " · " + (selected < 0 ? "À renseigner" : VGP_LABELS[selected]),
                () -> new AlertDialog.Builder(this).setTitle(label)
                    .setSingleChoiceItems(VGP_LABELS, selected, (dialog, which) -> {
                        setVgpValue(answer, key, VGP_STATES[which]);
                        dialog.dismiss();
                        refresh.run();
                    }).setNegativeButton("Annuler", null).show());
    }

    private static boolean vgpHasAnomaly(JSONObject answer) {
        return "NS".equals(answer.optString("state")) || "NV".equals(answer.optString("state"))
                || "NS".equals(answer.optString("test_state")) || "NV".equals(answer.optString("test_state"));
    }

    private static boolean vgpPointComplete(JSONObject answer, boolean dual) {
        if (answer == null || !java.util.Arrays.asList(VGP_STATES).contains(answer.optString("state"))) return false;
        return !dual || (java.util.Arrays.asList(VGP_STATES).contains(answer.optString("test_state"))
                && (!vgpHasAnomaly(answer) || !answer.optString("note").isEmpty()));
    }

    private void concludeVgp(JSONObject equipment, JSONObject draft, JSONArray items) {
        form("Conclusion de la VGP", new String[]{"Date du controle", "Periodicite",
                "Prochaine echeance manuelle (facultatif)", "Resultat du controle",
                "Organisme / vérificateur", "Référence du rapport", "Observations générales"}, null, values -> {
            JSONObject answers = draft.getJSONObject("checklist");
            JSONObject checklist = new JSONObject();
            boolean anomaly = false;
            for (int i = 0; i < items.length(); i++) {
                String id = items.getJSONArray(i).getString(0);
                JSONObject answer = answers.getJSONObject(id);
                checklist.put(id, answer);
                anomaly |= vgpHasAnomaly(answer);
            }
            String result;
            switch(values[3]) {
                case "Conforme":
                    if (anomaly) throw new Exception("Un point est non satisfaisant ou non vérifié. Choisissez une conclusion adaptée.");
                    result = "pass";
                    break;
                case "Avec observations": result = "observations"; break;
                case "Non conforme": result = "fail"; break;
                default: throw new Exception("Choisissez une conclusion.");
            }

            JSONObject control = new JSONObject();
            control.put("equipment_id", equipment.getInt("id"));
            control.put("kind", "vgp");
            control.put("template_code", draft.getString("template_code"));
            control.put("checklist", checklist);
            java.time.LocalDate performed = java.time.LocalDate.parse(values[0]);
            control.put("performed_on", performed.toString());
            control.put("result", result);
            control.put("inspector", values[4]);
            control.put("report_reference", values[5]);
            control.put("notes", values[6]);
            if (values[1].matches("(3|6|12|24) mois")) {
                int months = Integer.parseInt(values[1].split(" ")[0]);
                control.put("interval_months", months);
                control.put("next_due_on", performed.plusMonths(months).toString());
            } else {
                if (values[2].isEmpty()) throw new Exception("Choisissez une périodicité ou indiquez une échéance.");
                control.put("next_due_on", java.time.LocalDate.parse(values[2]).toString());
            }
            db.enqueueVgp(equipment.getInt("id"), control);
            SyncWorker.enqueue(this);
            message("VGP enregistrée sur ce téléphone. Elle sera synchronisée avec le serveur.");
        });
    }

    private void askControlPhoto(JSONObject control){
        stagedControl=control;capturedPages.clear();
        new AlertDialog.Builder(this).setTitle("Rapport CT")
                .setMessage("Photographier le rapport papier et convertir 1 ou 2 pages en PDF ?")
                .setPositiveButton("Prendre une photo",(d,w)->takeControlPhoto())
                .setNegativeButton("Sans document",(d,w)->queueStagedControl("")).show();
    }

    private void takeControlPhoto(){
        try{
            File folder=new File(getCacheDir(),"controle_photo");
            if(!folder.exists()&&!folder.mkdirs())throw new Exception("Dossier photo inaccessible");
            cameraFile=File.createTempFile("controle-",".jpg",folder);
            Uri uri=FileProvider.getUriForFile(this,
                    getPackageName()+".fileprovider",cameraFile);
            picture.launch(uri);
        }catch(Exception e){message("Appareil photo : "+e.getMessage());}
    }

    private void finishControlPdf(){
        try{
            File pdf=ControlPDF.build(this,capturedPages);
            queueStagedControl(pdf.getAbsolutePath());
            message("Rapport PDF conserve pour la synchronisation");
        }catch(Exception e){message("PDF non cree : "+e.getMessage());}
        finally{
            for(File file:capturedPages)file.delete();
            capturedPages.clear();
        }
    }

    private void queueStagedControl(String filePath){
        if(stagedControl==null)return;
        db.enqueue("control.record",stagedControl,filePath);
        stagedControl=null;SyncWorker.enqueue(this);
        message("Controle en attente de synchronisation");
    }
    private void stock(JSONObject item,boolean receipt){
        List<JSONObject> warehouses=db.list("warehouses",100);
        if(warehouses.isEmpty()){message("Aucun magasin en cache. Synchronisez.");return;}
        String[] names=new String[warehouses.size()];
        for(int i=0;i<names.length;i++)names[i]=warehouses.get(i).optString("code");
        new AlertDialog.Builder(this).setTitle("Choisir un magasin")
                .setItems(names,(d,which)->{
                    if(receipt) {
                        stockForm(item,warehouses.get(which),true,null);
                    } else {
                        List<JSONObject> equipments=db.list("equipment",10000);
                        String[] equipmentsNames=new String[equipments.size()+1];
                        equipmentsNames[0]="Consommation generale (sans equipement)";
                        for(int i=0;i<equipments.size();i++)equipmentsNames[i+1]=labelOf(equipments.get(i),true);
                        new AlertDialog.Builder(this)
                                .setTitle("Affecter la sortie a un materiel")
                                .setItems(equipmentsNames,(dialog,index)->stockForm(item,warehouses.get(which),
                                        false,index==0?null:equipments.get(index-1)))
                                .setNegativeButton("Annuler",null).show();
                    }
                }).show();
    }

    private void stockForm(JSONObject item,JSONObject warehouse,boolean receipt,JSONObject equipment){
        form(receipt?"Entree de stock":"Sortie de stock",
                receipt?new String[]{"Quantite","Prix unitaire","Bon de livraison"}:
                        new String[]{"Quantite","Motif de la sortie"},null,values->{
                    if(new java.math.BigDecimal(values[0]).compareTo(java.math.BigDecimal.ZERO)<=0)
                        throw new Exception("Quantite positive obligatoire");
                    JSONObject x=new JSONObject();
                    x.put("item_id",item.getInt("id"));
                    x.put("warehouse_id",warehouse.getInt("id"));
                    x.put("quantity",values[0]);
                    if(receipt) {
                        if(values[1].isEmpty())throw new Exception("Prix unitaire obligatoire");
                        x.put("unit_cost",values[1]);x.put("document",values[2]);
                    }else{
                        if(values[1].isEmpty())throw new Exception("Motif obligatoire");
                        x.put("reason",values[1]);
                        if(equipment!=null)x.put("equipment_id",equipment.getInt("id"));
                    }
                    db.enqueue(receipt?"stock.receive":"stock.issue",x);
                    SyncWorker.enqueue(this);
                    message("Mouvement conserve en local jusqu'a confirmation serveur");
                });
    }
    private void queue(){
        page("Operations en attente");
        List<JSONObject> rows=db.pending();
        label(rows.size()+" opération(s) en attente de confirmation du serveur.");
        for(JSONObject x:rows){
            label(x.optString("kind")+" - "+x.optString("operation_id"));
            if(!x.optString("last_error").isEmpty())label("Erreur : "+x.optString("last_error"));
        }
        button("Relancer synchronisation",()->{SyncWorker.enqueue(this);message("Synchronisation programmee");});
        button("Retour",this::showHome);
    }
    @Override protected void onDestroy(){super.onDestroy();executor.shutdown();db.close();}
}
