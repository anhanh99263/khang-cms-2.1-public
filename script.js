const groups=[{"icon": "🎵", "name": "Âm nhạc", "items": ["Nhạc Trẻ Việt", "Album Việt mới", "Nhạc trữ tình", "Nhạc vàng", "Nhạc remix", "Audition Music", "Nhạc Rap Việt", "Nhạc phim & game", "Nhạc Hoa", "Nhạc Hàn / K-Pop", "Nhạc Nhật", "Nhạc quốc tế", "Nhạc Dance / DJ", "Nhạc không lời", "Radio Online", "Cải lương & dân ca"]}, {"icon": "🎬", "name": "Phim & video", "items": ["Phim tổng hợp", "Phim online", "Video tổng hợp", "Clip vui chọn lọc", "Hài Hoài Linh", "Mr. Bean", "Tom & Jerry", "Truyện cổ tích", "Truyện ma", "Kể chuyện online"]}, {"icon": "🖼️", "name": "Hình ảnh", "items": ["Girl xinh", "Manga - Anime", "Avatar Yahoo", "Hình baby", "Ảnh nghệ thuật", "Ảnh vui", "Hình game Fantasy", "Ảnh ảo giác", "Hình nền dễ thương"]}, {"icon": "😂", "name": "Thư giãn", "items": ["Truyện cười", "Thơ vui", "Ca dao hiện đại", "Góc hài hước", "Những câu nói vui", "Đố vui", "Chuyện tình cảm"]}, {"icon": "📚", "name": "Góc kiến thức", "items": ["Ebook Việt Nam", "Sách văn học", "Sách lịch sử", "Sách kinh tế", "Sách ẩm thực", "Học HTML cơ bản", "Thủ thuật Windows", "Bảng mã màu", "Thư viện JavaScript"]}, {"icon": "🌐", "name": "Tiện ích", "items": ["Từ điển online", "Chuyển đổi đơn vị", "Tìm kiếm files", "Danh bạ điện thoại", "Thời tiết", "Kết quả bóng đá", "Liên kết nhanh"]}];const resources=[["Trang giải trí xưa", "assets/tranggiaitri.html"], ["Trang chính lưu trữ", "assets/trangchinh1.html"], ["Danh bạ", "assets/danhba.html"], ["Từ điển", "assets/tudien.html"], ["Tin tức", "assets/tintuc.html"], ["Khu trò chuyện", "assets/chat.html"], ["Góc dân chơi", "assets/danchoi.html"], ["Thư viện hình ảnh", "assets/list-hinh-anh.html"]];
const menu=document.getElementById('menuGroups');
menu.innerHTML=groups.map((g,i)=>`<details class="group" ${i===0?'open':''}><summary><span>${g.icon}</span>${g.name}</summary><div class="group-items">${g.items.map(x=>`<a href="#archive" data-search="${x.toLowerCase()}">${x}</a>`).join('')}</div></details>`).join('');
const makeLinks=(arr)=>arr.map(([name,url])=>`<a href="${url}" target="_blank" rel="noopener">↗ ${name}</a>`).join('');
document.getElementById('resourceLinks').innerHTML=makeLinks(resources.slice(0,4));document.getElementById('archiveLinks').innerHTML=makeLinks(resources);
document.getElementById('year').textContent=new Date().getFullYear();
function tick(){const d=new Date();document.getElementById('clock').textContent=d.toLocaleDateString('vi-VN',{weekday:'short',day:'2-digit',month:'2-digit',year:'numeric'})+' · '+d.toLocaleTimeString('vi-VN');}tick();setInterval(tick,1000);
document.getElementById('themeBtn').addEventListener('click',()=>document.body.classList.toggle('dark'));
document.getElementById('menuToggle').addEventListener('click',()=>{document.getElementById('sidebar').classList.toggle('open');document.querySelector('.navinner').classList.toggle('menu-open');});

const backgroundMusic=document.getElementById('backgroundMusic');
const musicToggle=document.getElementById('musicToggle');
if(backgroundMusic&&musicToggle){
  backgroundMusic.volume=.45;
  const setMusicState=(playing)=>{
    musicToggle.setAttribute('aria-pressed',String(playing));
    musicToggle.setAttribute('aria-label',playing?'Tắt nhạc nền':'Bật nhạc nền');
    musicToggle.querySelector('span').textContent=playing?'Tắt nhạc nền':'Phát nhạc nền';
    musicToggle.classList.toggle('playing',playing);
  };
  musicToggle.addEventListener('click',async()=>{
    if(!backgroundMusic.paused){backgroundMusic.pause();setMusicState(false);return;}
    try{await backgroundMusic.play();setMusicState(true);}
    catch{musicToggle.querySelector('span').textContent='Chạm để phát nhạc';}
  });
  backgroundMusic.play().then(()=>setMusicState(true)).catch(()=>{});
  backgroundMusic.addEventListener('play',()=>setMusicState(true));
  backgroundMusic.addEventListener('pause',()=>setMusicState(false));
}


// Lightweight animated snowfall. Pauses when the tab is hidden.
(()=>{
  const canvas=document.getElementById('snowCanvas');
  if(!canvas) return;
  const ctx=canvas.getContext('2d');
  const reduceMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let width=0,height=0,flakes=[],raf=0;
  const count=reduceMotion?24:95;
  function resize(){
    const dpr=Math.min(window.devicePixelRatio||1,2);
    width=window.innerWidth;height=window.innerHeight;
    canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
    canvas.style.width=width+'px';canvas.style.height=height+'px';
    ctx.setTransform(dpr,0,0,dpr,0,0);
    flakes=Array.from({length:count},()=>({x:Math.random()*width,y:Math.random()*height,r:1+Math.random()*3.1,v:.45+Math.random()*1.25,drift:(Math.random()-.5)*.65,phase:Math.random()*Math.PI*2,alpha:.35+Math.random()*.55}));
  }
  function draw(){
    ctx.clearRect(0,0,width,height);
    for(const f of flakes){
      f.phase+=.012;f.x+=f.drift+Math.sin(f.phase)*.25;f.y+=f.v;
      if(f.y>height+8){f.y=-8;f.x=Math.random()*width;}
      if(f.x>width+8)f.x=-8;if(f.x< -8)f.x=width+8;
      ctx.beginPath();ctx.arc(f.x,f.y,f.r,0,Math.PI*2);
      ctx.fillStyle=`rgba(255,255,255,${f.alpha})`;ctx.fill();
    }
    raf=requestAnimationFrame(draw);
  }
  function visibility(){if(document.hidden){cancelAnimationFrame(raf);}else{cancelAnimationFrame(raf);draw();}}
  window.addEventListener('resize',resize,{passive:true});
  document.addEventListener('visibilitychange',visibility);
  resize();draw();
})();
