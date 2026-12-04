document.addEventListener('DOMContentLoaded',()=>{
  if(!window.Chart)return;
  if(Chart.defaults&&Chart.defaults.font)Chart.defaults.font.family="'Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif";
  const read=id=>{const el=document.getElementById(id);return el?{labels:(el.dataset.labels||'').split(',').filter(Boolean),values:(el.dataset.values||'').split(',').filter(Boolean).map(Number)}:{labels:[],values:[]};};
  const colors=['#1D4ED8','#3B82F6','#12304A','#0284C7','#15803D','#D97706','#DC2626','#64748B'];
  const status=read('chartData'),statusEl=document.getElementById('statusChart');
  if(statusEl)new Chart(statusEl,{type:'doughnut',data:{labels:status.labels.map(x=>x.replaceAll('_',' ')),datasets:[{data:status.values,backgroundColor:colors,borderWidth:0,hoverOffset:5}]},options:{cutout:'68%',plugins:{legend:{position:'bottom',labels:{usePointStyle:true,padding:14}}}}});
  const category=read('categoryData'),categoryEl=document.getElementById('categoryChart');
  if(categoryEl)new Chart(categoryEl,{type:'bar',data:{labels:category.labels.map(x=>x.replaceAll('_',' ')),datasets:[{label:'Applications',data:category.values,backgroundColor:'#1D4ED8',borderRadius:5}]},options:{indexAxis:'y',plugins:{legend:{display:false}},scales:{x:{beginAtZero:true,ticks:{precision:0}},y:{grid:{display:false}}}}});
  const monthly=read('monthlyData'),monthlyEl=document.getElementById('monthlyChart');
  if(monthlyEl)new Chart(monthlyEl,{type:'line',data:{labels:monthly.labels,datasets:[{label:'Applications',data:monthly.values,borderColor:'#1D4ED8',backgroundColor:'#1D4ED81c',fill:true,tension:.3,pointRadius:3}]},options:{plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
  const department=read('departmentData'),departmentEl=document.getElementById('departmentChart');
  if(departmentEl && department.values.length)new Chart(departmentEl,{type:'bar',data:{labels:department.labels,datasets:[{label:'Cases',data:department.values,backgroundColor:'#12304A',borderRadius:5}]},options:{plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
});
