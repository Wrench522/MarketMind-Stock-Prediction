const $ = id => document.getElementById(id);
let currentTicker = "AAPL";
const money = n => "$" + Number(n).toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2});
$("today").textContent = new Date().toLocaleDateString(undefined,{month:"short",day:"numeric",year:"numeric"});

async function analyze(ticker=currentTicker){
  currentTicker = ticker.toUpperCase().trim();
  if(!currentTicker) return;
  $("tickerSearch").value = currentTicker;
  $("suggestions").style.display = "none";
  $("notice").classList.add("hidden");
  $("searchBtn").disabled = true; $("searchBtn").textContent = "Loading…";
  try{
    const period = $("period").value;
    const response = await fetch(`/api/analyze?ticker=${encodeURIComponent(currentTicker)}&period=${period}`);
    const d = await response.json();
    if(!response.ok) throw new Error(d.error || "Unable to load this stock.");
    $("stockTitle").innerHTML = `${d.company} <span class="ticker-pill">${d.ticker}</span>`;
    $("currentPrice").textContent = money(d.current_price);
    $("predictedPrice").textContent = money(d.predicted_price);
    $("predictedChange").textContent = `${d.change_pct >= 0 ? "+" : ""}${d.change_pct}% estimated over 7 trading days`;
    $("confidence").textContent = d.confidence;
    $("confidenceBar").style.width = d.confidence + "%";
    $("mae").textContent = money(d.mae);
    $("updatedAt").textContent = d.last_updated;
    $("direction").textContent = d.change_pct >= 0 ? "↗ Potential upward movement" : "↘ Potential downward movement";
    $("direction").style.color = d.change_pct >= 0 ? "#16815b" : "#c16b5a";
    $("day7").textContent = money(d.predicted_price);
    $("downloadReport").href = `/api/report?ticker=${encodeURIComponent(d.ticker)}&period=${period}`;
    if(d.demo){
      $("notice").textContent = "Live market data could not be reached. Showing clearly labelled simulated sample data for this ticker; connect to the internet to try live Yahoo Finance data.";
      $("notice").classList.remove("hidden");
    }
    drawHistory(d); drawForecast(d);
  }catch(e){
    $("notice").textContent = e.message; $("notice").classList.remove("hidden");
  }finally{$("searchBtn").disabled=false;$("searchBtn").innerHTML='Analyze <span>→</span>';}
}
function layoutBase(){
 return {paper_bgcolor:"rgba(0,0,0,0)",plot_bgcolor:"rgba(0,0,0,0)",margin:{l:48,r:15,t:10,b:35},
  font:{family:"DM Sans, sans-serif",size:10,color:"#89968e"},
  xaxis:{showgrid:false,zeroline:false,tickfont:{size:9},linecolor:"#edf1ee"},
  yaxis:{gridcolor:"#f0f3f1",zeroline:false,tickprefix:"$",tickfont:{size:9}},
  hovermode:"x unified"};
}
function drawHistory(d){
 Plotly.react("historyChart",[{x:d.dates,y:d.prices,type:"scatter",mode:"lines",name:"Close",
  line:{color:"#16815b",width:2},fill:"tozeroy",fillcolor:"rgba(22,129,91,.07)",
  hovertemplate:"%{x}<br><b>$%{y:.2f}</b><extra></extra>"}],
  {...layoutBase(),showlegend:false},{responsive:true,displayModeBar:false});
}
function drawForecast(d){
 const lastDate=d.dates[d.dates.length-1], lastPrice=d.prices[d.prices.length-1];
 Plotly.react("forecastChart",[
  {x:[lastDate,...d.future_dates],y:[lastPrice,...d.predictions],type:"scatter",mode:"lines+markers",
   name:"Forecast",line:{color:"#7868d8",width:2,dash:"dot"},marker:{size:6,color:"#7868d8"},
   hovertemplate:"%{x}<br><b>$%{y:.2f}</b><extra></extra>"},
  {x:[lastDate],y:[lastPrice],type:"scatter",mode:"markers",showlegend:false,marker:{size:8,color:"#16815b"},
   hovertemplate:"Last close<br><b>$%{y:.2f}</b><extra></extra>"}
 ],{...layoutBase(),showlegend:false,shapes:[{type:"line",x0:lastDate,x1:lastDate,y0:0,y1:1,yref:"paper",line:{color:"#d9dfdb",dash:"dot"}}]},
 {responsive:true,displayModeBar:false});
}
let searchTimer;
$("tickerSearch").addEventListener("input",()=>{
 clearTimeout(searchTimer); const q=$("tickerSearch").value.trim();
 if(q.length<1){$("suggestions").style.display="none";return;}
 searchTimer=setTimeout(async()=>{
  try{
   const res=await fetch(`/api/search?q=${encodeURIComponent(q)}`), items=await res.json();
   const box=$("suggestions"); box.innerHTML="";
   items.forEach(item=>{
    const b=document.createElement("button");b.className="suggestion";
    const left=document.createElement("span");left.textContent=item.name;
    const right=document.createElement("small");right.textContent=item.symbol+" · "+item.exchange;
    b.append(left,right);b.onclick=()=>analyze(item.symbol);box.appendChild(b);
   });
   box.style.display=items.length?"block":"none";
  }catch(e){}
 },250);
});
$("searchBtn").addEventListener("click",()=>analyze($("tickerSearch").value));
$("tickerSearch").addEventListener("keydown",e=>{if(e.key==="Enter")analyze($("tickerSearch").value);});
$("period").addEventListener("change",()=>analyze());
document.querySelectorAll(".chip").forEach(b=>b.addEventListener("click",()=>analyze(b.dataset.ticker)));
document.addEventListener("click",e=>{if(!e.target.closest(".search-wrap"))$("suggestions").style.display="none";});
analyze("AAPL");
