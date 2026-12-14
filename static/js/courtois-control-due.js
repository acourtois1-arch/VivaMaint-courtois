/* Preview calendaire sur le web. Django recalcule et valide la date a l'enregistrement. */
(function(){
  "use strict";
  const day=document.getElementById("id_performed_on");
  const period=document.getElementById("id_interval_months");
  const next=document.getElementById("id_next_due_on");
  if(!day||!period||!next)return;
  function refresh(){
    if(!period.value){next.readOnly=false;return;}
    next.readOnly=true;
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day.value)){next.value="";return;}
    const bits=day.value.split("-").map(Number);
    const absolute=(bits[1]-1)+Number(period.value);
    const y=bits[0]+Math.floor(absolute/12),m=absolute%12+1;
    const finalDay=new Date(Date.UTC(y,m,0)).getUTCDate();
    next.value=[y,String(m).padStart(2,"0"),String(Math.min(bits[2],finalDay)).padStart(2,"0")].join("-");
  }
  day.addEventListener("change",refresh);
  period.addEventListener("change",refresh);
  refresh();
})();
