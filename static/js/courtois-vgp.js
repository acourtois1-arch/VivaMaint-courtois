/* Grille VGP locale : les champs de l'examen et des essais sont independants. */
(function () {
  "use strict";
  const config=document.getElementById("courtois-vgp-templates");
  const kind=document.getElementById("id_kind");
  const model=document.getElementById("id_template_code");
  const hidden=document.getElementById("id_checklist_data");
  const panel=document.getElementById("courtois-vgp-checklist");
  const list=document.getElementById("courtois-vgp-checklist-items");
  if(!config||!kind||!model||!hidden||!panel||!list)return;
  const templates=JSON.parse(config.textContent);
  let current={};
  try{current=JSON.parse(hidden.value||"{}");}catch(e){current={};}
  if(!current||Array.isArray(current)||typeof current!=="object")current={};

  const statuses=[
    ["","— A renseigner —"],
    ["S","S — Satisfaisant"],
    ["NS","NS — Non satisfaisant"],
    ["SO","SO — Sans objet"],
    ["NV","NV — Non verifie"],
    ["NA","NA — Non applicable"]
  ];
  function selectField(label,value){
    const select=document.createElement("select");
    select.className="form-select";
    select.setAttribute("aria-label",label);
    statuses.forEach(function(status){
      const option=document.createElement("option");
      option.value=status[0];option.textContent=status[1];select.append(option);
    });
    select.value=value||"";
    return select;
  }
  function updateHidden(){
    const data={};
    list.querySelectorAll("[data-vgp-id]").forEach(function(row){
      const id=row.dataset.vgpId;
      const fields=row.querySelectorAll("select");
      data[id]={state:fields[0].value,note:row.querySelector("input").value.slice(0,1000)};
      if(fields.length>1)data[id].test_state=fields[1].value;
    });
    hidden.value=JSON.stringify(data);
    current=data;
  }
  function render(){
    list.replaceChildren();
    const template=kind.value==="vgp"?templates[model.value]:null;
    panel.hidden=!template;
    if(!template){hidden.value="{}";current={};return;}
    const header=document.createElement("h3");
    header.textContent=template.title;header.className="fs-6 mt-2";list.append(header);
    let previousGroup="";
    template.items.forEach(function(item){
      const id=item[0],title=item[1],group=item[2]||"";
      if(group&&group!==previousGroup){
        const heading=document.createElement("h4");
        heading.textContent=group;
        heading.className="h6 bg-light border rounded px-2 py-2 mt-3";
        list.append(heading);
      }
      previousGroup=group;
      const saved=current[id]||{};
      const row=document.createElement("div");
      row.className="row g-2 align-items-center py-2 border-bottom";
      row.dataset.vgpId=id;
      const titleCol=document.createElement("div");
      titleCol.className=template.dual_state?"col-lg-4":"col-lg-5";
      const fieldLabel=document.createElement("label");
      fieldLabel.className="form-label mb-0";fieldLabel.textContent=title;
      titleCol.append(fieldLabel);row.append(titleCol);
      const selectCol=document.createElement("div");
      selectCol.className=template.dual_state?"col-lg-2":"col-lg-3";
      const label=document.createElement("div");
      label.className="small muted";label.textContent="Etat / presence";
      selectCol.append(label);
      const select=selectField(title+" — Etat",saved.state);
      selectCol.append(select);row.append(selectCol);
      if(template.dual_state){
        const testCol=document.createElement("div");
        testCol.className="col-lg-2";
        const testLabel=document.createElement("div");
        testLabel.className="small muted";testLabel.textContent="Essai";
        testCol.append(testLabel);
        const test=selectField(title+" — Essai",saved.test_state);
        testCol.append(test);row.append(testCol);
        test.addEventListener("change",updateHidden);
      }
      const noteCol=document.createElement("div");
      noteCol.className="col-lg-4";
      const input=document.createElement("input");
      input.type="text";input.className="form-control";input.maxLength=1000;
      input.placeholder="Observation, essai ou n° anomalie";
      input.value=saved.note||"";
      noteCol.append(input);row.append(noteCol);list.append(row);
      select.addEventListener("change",updateHidden);
      input.addEventListener("input",updateHidden);
    });
    updateHidden();
  }
  model.addEventListener("change",function(){current={};render();});
  kind.addEventListener("change",render);
  render();
})();
