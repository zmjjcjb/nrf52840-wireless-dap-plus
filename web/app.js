import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

// ===================== COMPONENT METADATA & EXPLODE VECTORS =====================
// Note: GLB is Y-up (Blender +Z -> Three +Y, Blender +Y (USB-C) -> Three -Z, Blender -Y (SWD) -> Three +Z)
// Root is scaled 0.1 (so 10 mm = 1.0 Three.js unit in world space, inside Root local units = mm!)
const PARTS = [
  {
    key: 'Screws_M2',
    name: 'M2×10 沉头内六角螺钉 ×4',
    tag: '结构紧固',
    color: '#94a3b8',
    explode: [0, 56, 0],
    anchor: [11.2, 7.2, -19.5],
    desc: '4 颗 304 不锈钢 M2×10 沉头螺钉位于 (±11.20, ±19.50)，从顶盖沉头孔穿过载板四角 Ø2.2 mm 安装孔锁入底壳预埋自攻底孔，实现零松动三明治压紧。',
    specs: ['规格：M2 × 10 mm 沉头内六角', '孔位：(±11.20, ±19.50) mm', '避让：与 ProMicro 留 0.41 mm 安全净距']
  },
  {
    key: 'Case_Lid',
    name: '一体化压紧顶盖 · LED 导光窗',
    tag: '3D 打印顶盖',
    color: '#38bdf8',
    explode: [0, 44, 0],
    anchor: [0, 7.3, -14.0],
    desc: '外轮廓 30.40 × 48.20 mm 与底壳 100% 齐平对称。内侧集成 4 根 Ø3.8 mm 压板定位套筒，免支撑反扣打印；集成 Ø2.2 mm LED 导光窗与定位止口筋。',
    specs: ['壁厚：1.60 mm（免支撑平面打印）', '网格检验：2,134 三角面 · 0 非流形边', '材质建议：PETG / PLA（禁用碳纤/金属粉）']
  },
  {
    key: 'ProMicro_Module',
    name: 'ProMicro nRF52840 核心模块',
    tag: '主控 SoC',
    color: '#a78bfa',
    explode: [0, 31, 0],
    anchor: [0, 2.2, -5.0],
    desc: '搭载 Nordic nRF52840（64 MHz Cortex-M4F，1 MB Flash / 256 KB RAM，+8 dBm 2.4 GHz 射频）与板载 USB-C 座。A 方案将原被 USB 金属壳遮挡的板载天线切断，从馈点飞线引出至外置 FPC 天线。',
    specs: ['芯片：nRF52840 QFN73 · 1M PHY -95 dBm', '固件：Wireless DAPLink (PIN_MODE=LEFT_HS)', '刷写：支持纯串口 1200bps DFU 免硬件刷写']
  },
  {
    key: 'FPC_Antenna',
    name: '2.4 GHz 外置 FPC 天线 + 同轴馈线',
    tag: '射频核心',
    color: '#fb923c',
    explode: [-20, 22, 0],
    anchor: [-14.0, 1.0, 0.0],
    desc: '2.4 GHz 3 dBi 柔性 FPC 天线（10 × 28 mm）紧贴减薄至 1.0 mm 的左侧内壁，彻底摆脱 USB-C 金属壳与地平面屏蔽。通过 ≤6 mm 漆包线 + 0402 匹配网络 + RF1.13 同轴直焊馈电，实测链路提升 6~20 dB。',
    specs: ['频段/增益：2400–2500 MHz · ≥ 2~3 dBi', '实测距离：从 3~5 m 提升至 10~30 m', '侧壁窗口：左侧壳壁内减薄至 1.00 mm']
  },
  {
    key: 'Headers_2x12',
    name: '2×12 2.54 mm 镀金叠层排针',
    tag: '板间互联',
    color: '#fbbf24',
    explode: [0, 21, 0],
    anchor: [7.62, -1.2, 0.0],
    desc: '标准 2.54 mm 间距双排 12 Pin 镀金排针（行距 15.24 mm），塑体高 2.50 mm 将 ProMicro 模块稳定架高在载板之上，底部焊脚留足 1.60 mm 净空不顶底壳。',
    specs: ['间距/行距：2.54 mm / 15.24 mm', '叠层高度：2.50 mm 塑体隔离', '底层净空：1.60 mm 焊点避让空间']
  },
  {
    key: 'Carrier_PCB_v2',
    name: 'Plan A 载板 PCB v2.0（嘉立创 2 层）',
    tag: '0 DRC 载板',
    color: '#34d399',
    explode: [0, 11, 0],
    anchor: [-10.8, -2.5, -12.0],
    desc: '26.40 × 44.00 mm 2 层 FR4 载板。左侧开辟独立射频走廊（RF_IN + 0402 L1/C1 π 型匹配 + ANT 芯线/屏蔽双焊盘 + 双面禁铜区）；右侧内置 C2 100 nF 3V3 去耦电容；双面 GND 铺铜 + 87 颗缝合过孔，全项 0 DRC。',
    specs: ['规格：26.4 × 44.0 mm · 2L 1.6 mm · 1 oz HASL', '射频：左走廊双面禁铜 + 87 颗 GND 过孔', '最小线距/焊盘距：0.550 mm / 0.365 mm']
  },
  {
    key: 'Header_2x4_RA',
    name: '2×4 90° 弯针 SWD + UART 调试口',
    tag: '8-Pin 输出',
    color: '#facc15',
    explode: [0, 15, 11],
    anchor: [0, 0.2, 26.0],
    desc: '与开源无线 DAPLink 固件默认 PIN_MODE=LEFT_HS 100% 引脚一致：上排 GND / SWCLK / SWDIO / NRST，下排 TX / RX / 3V3 / GND，两端包地抗干扰，镀金弯针伸出外壳 5.5 mm 直插杜邦线。',
    specs: ['排列：2×4 2.54 mm 90° 弯针', '功能：CMSIS-DAP v2 SWD + 虚拟串口 UART', '伸出长度：5.5 mm（适配标准杜邦/牛角座）']
  },
  {
    key: 'Case_Body',
    name: '减薄天线窗底壳 · 精密阶梯螺柱',
    tag: '3D 打印底壳',
    color: '#60a5fa',
    explode: [0, 0, 0],
    anchor: [13.5, -4.5, 10.0],
    desc: '外观完全对称（30.40 × 48.20 × 13.00 mm），内部对左侧壁做 1.00 mm 减薄给 FPC 天线留出 1.0 mm 贴装仓。+Y 端精准跑道型 USB-C 开口，-Y 端 2×4 弯针窗口，底面 4 根阶梯螺柱托起载板。',
    specs: ['外形尺寸：30.40 × 48.20 × 14.60 mm（含盖）', '网格检验：1,942 三角面 · 0 非流形边', '端口对中：USB-C Z=10.55 mm · 零干涉']
  }
];

const CAMERA_PRESETS = {
  hero:      { pos: [6.8, 5.2, -7.8],  target: [0, 0.2, 0],     explode: 0.0,  xray: false, label: '完整外观' },
  exploded:  { pos: [-10.5, 7.6, 10.2], target: [-0.4, 2.2, 0.2], explode: 1.0,  xray: false, label: '爆炸分解' },
  xray:      { pos: [-6.8, 4.8, 7.8],  target: [0, 0.2, 0.3],   explode: 0.0,  xray: true,  label: '透明透视' },
  rf:        { pos: [-8.4, 3.6, -2.5], target: [-1.4, 1.4, -0.6], explode: 0.62, xray: false, label: '射频天线特写' },
  swd:       { pos: [-4.6, 3.4, 8.6],  target: [0, 0.2, 2.2],   explode: 0.18, xray: false, label: 'SWD 排针接口' },
  pcb:       { pos: [-0.4, 11.2, 3.2], target: [0, 1.0, 0.0],   explode: 0.72, xray: false, label: '俯视载板' },
};

const PINOUT_LEFT_HS = [
  { pin: 1, row: '上排左 1', sig: 'GND',   gpio: 'GND',   silk: 'GND', color: '#475569', role: '参考地（两端包地，降低 SWD 串扰）' },
  { pin: 2, row: '上排左 2', sig: 'SWCLK', gpio: 'P0.17', silk: '017', color: '#38bdf8', role: 'ARM SWD 调试时钟线（顶层直连）' },
  { pin: 3, row: '上排左 3', sig: 'SWDIO', gpio: 'P0.20', silk: '020', color: '#a78bfa', role: 'ARM SWD 双向数据线（底层直连）' },
  { pin: 4, row: '上排左 4', sig: 'NRST',  gpio: 'P1.00', silk: '100', color: '#f472b6', role: '目标芯片硬件复位（可选连接）' },
  { pin: 5, row: '下排左 1', sig: 'TX',    gpio: 'P0.22', silk: '022', color: '#34d399', role: 'DAPLink UART TX → 目标板 RX' },
  { pin: 6, row: '下排左 2', sig: 'RX',    gpio: 'P0.24', silk: '024', color: '#fbbf24', role: 'DAPLink UART RX ← 目标板 TX' },
  { pin: 7, row: '下排左 3', sig: '3V3',   gpio: 'VCC',   silk: 'VCC', color: '#f87171', role: '3.3V 对外供电（0.50mm 粗线 + 100nF 去耦）' },
  { pin: 8, row: '下排左 4', sig: 'GND',   gpio: 'GND',   silk: 'GND', color: '#475569', role: '参考地（与 Pin 1 双端接地回流）' },
];

// ===================== THREE.JS ENGINE =====================
function initViewer() {
  const container = document.getElementById('viewport3d');
  const hotspotLayer = document.getElementById('hotspotLayer');
  const loadingOverlay = document.getElementById('loadingOverlay');
  if (!container) return;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, container.clientWidth / container.clientHeight, 0.1, 200);
  camera.position.set(6.8, 5.2, -7.8);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.22;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(renderer.domElement);

  // Studio IBL environment
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.85;

  // Studio Lights
  const keyLight = new THREE.DirectionalLight(0xfffaf0, 2.2);
  keyLight.position.set(10, 16, -8);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.bias = -0.0005;
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xd8ecff, 1.2);
  fillLight.position.set(-12, 9, 10);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.9);
  rimLight.position.set(4, 6, 14);
  scene.add(rimLight);

  // Subtle architectural grid floor
  const grid = new THREE.GridHelper(28, 28, 0x1e3a5f, 0x111e30);
  grid.position.y = -0.76;
  grid.material.opacity = 0.42;
  grid.material.transparent = true;
  scene.add(grid);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.065;
  controls.minDistance = 3.2;
  controls.maxDistance = 26.0;
  controls.target.set(0, 0.2, 0);

  // State
  const state = {
    explodeTarget: 0.0,
    explodeCurrent: 0.0,
    autoExplode: false,
    autoDir: 1,
    xray: false,
    showHotspots: true,
    selectedKey: null,
    camAnim: null,
    partNodes: {},
    basePos: {},
    origShellMats: {},
    xrayMat: new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(0x93c5fd),
      roughness: 0.14,
      metalness: 0.05,
      transmission: 0.72,
      transparent: true,
      opacity: 0.34,
      ior: 1.49,
      depthWrite: false,
    }),
    rootNode: null,
  };

  // Load real Blender GLB (from base64 offline variable OR HTTP fetch!)
  const loader = new GLTFLoader();
  const onLoaded = (gltf) => {
    const model = gltf.scene;
    scene.add(model);

    model.traverse((obj) => {
      if (obj.isMesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
      }
      if (obj.name === 'DAPLink_v2_Root') {
        state.rootNode = obj;
      }
      const pDef = PARTS.find((p) => p.key === obj.name);
      if (pDef) {
        state.partNodes[pDef.key] = obj;
        state.basePos[pDef.key] = obj.position.clone();
      }
      if (obj.name === 'Case_Body_Mesh' || obj.name === 'Case_Lid_Mesh') {
        state.origShellMats[obj.name] = obj.material;
      }
    });

    buildPartListUI();
    buildHotspotsUI();
    if (loadingOverlay) loadingOverlay.classList.add('hidden');
    // Gentle intro sweep into partial explode after 0.6s
    setTimeout(() => {
      applyPreset('exploded');
      setTimeout(() => {
        // Keep at dramatic 82% exploded showcase on first load!
        setExplodeTarget(0.82);
      }, 300);
    }, 350);
  };

  if (window.DAPLINK_GLB_BASE64) {
    const binStr = atob(window.DAPLINK_GLB_BASE64);
    const bytes = new Uint8Array(binStr.length);
    for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
    loader.parse(bytes.buffer, '', onLoaded, (err) => {
      console.error('GLB parse error:', err);
      if (loadingOverlay) loadingOverlay.innerHTML = '<span>3D 模型解析失败</span>';
    });
  } else {
    loader.load('./models/daplink_v2.glb', onLoaded, undefined, (err) => {
      console.error('GLB load error:', err);
      if (loadingOverlay) loadingOverlay.innerHTML = '<span>请通过本地 HTTP 服务或检查 models/daplink_v2.glb</span>';
    });
  }

  // Smooth camera transition
  function flyCamera(pos, target) {
    state.camAnim = {
      startPos: camera.position.clone(),
      endPos: new THREE.Vector3(...pos),
      startTarget: controls.target.clone(),
      endTarget: new THREE.Vector3(...target),
      t: 0,
    };
  }

  function setExplodeTarget(val) {
    state.explodeTarget = Math.max(0, Math.min(1, val));
    const slider = document.getElementById('explodeSlider');
    const pct = document.getElementById('explodePct');
    if (slider) slider.value = Math.round(state.explodeTarget * 100);
    if (pct) pct.textContent = `${Math.round(state.explodeTarget * 100)}%`;
  }

  function setXray(enabled) {
    state.xray = enabled;
    const btn = document.getElementById('btnXray');
    if (btn) btn.classList.toggle('active', enabled);
    for (const [mName, origMat] of Object.entries(state.origShellMats)) {
      const mObj = scene.getObjectByName(mName);
      if (mObj) mObj.material = enabled ? state.xrayMat : origMat;
    }
  }

  function applyPreset(name) {
    const p = CAMERA_PRESETS[name];
    if (!p) return;
    state.autoExplode = false;
    updateAutoBtn();
    setExplodeTarget(p.explode);
    setXray(p.xray);
    flyCamera(p.pos, p.target);
    document.querySelectorAll('.preset-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.preset === name);
    });
  }

  function selectPart(key) {
    state.selectedKey = (state.selectedKey === key) ? null : key;
    const infoCard = document.getElementById('partInspector');
    document.querySelectorAll('.layer-item').forEach((el) => {
      el.classList.toggle('selected', el.dataset.key === state.selectedKey);
    });
    document.querySelectorAll('.hotspot-dot').forEach((el) => {
      el.classList.toggle('selected', el.dataset.key === state.selectedKey);
    });

    // Subtle visual emphasis on non-selected parts when one is selected
    for (const p of PARTS) {
      const node = state.partNodes[p.key];
      if (!node) continue;
      node.traverse((ch) => {
        if (!ch.isMesh) return;
        if (ch.material && 'emissive' in ch.material && ch.name !== 'SMD_LED_Emitter' && ch.name !== 'LED_Light_Pipe' && ch.name !== 'Lid_Accent_Bar') {
          if (state.selectedKey === p.key) {
            ch.material.emissive.setHex(0x13384d);
          } else {
            ch.material.emissive.setHex(0x000000);
          }
        }
      });
    }

    if (!state.selectedKey) {
      if (infoCard) infoCard.classList.add('empty');
      return;
    }
    const p = PARTS.find((x) => x.key === state.selectedKey);
    if (p && infoCard) {
      infoCard.classList.remove('empty');
      infoCard.innerHTML = `
        <div class="insp-head">
          <span class="insp-badge" style="background:${p.color}22;color:${p.color};border-color:${p.color}55">${p.tag}</span>
          <button class="insp-close" id="closeInsp" title="关闭">×</button>
        </div>
        <h4>${p.name}</h4>
        <p>${p.desc}</p>
        <ul class="insp-specs">${p.specs.map((s) => `<li>${s}</li>`).join('')}</ul>
      `;
      document.getElementById('closeInsp')?.addEventListener('click', () => selectPart(null));
    }
  }

  function buildPartListUI() {
    const list = document.getElementById('layerList');
    if (!list) return;
    list.innerHTML = '';
    for (const p of PARTS) {
      const row = document.createElement('div');
      row.className = 'layer-item';
      row.dataset.key = p.key;
      row.innerHTML = `
        <span class="layer-dot" style="background:${p.color}"></span>
        <div class="layer-meta">
          <div class="layer-title">${p.name}</div>
          <div class="layer-tag">${p.tag}</div>
        </div>
        <button class="eye-btn" title="显示/隐藏" data-vis="${p.key}">👁</button>
      `;
      row.addEventListener('click', (e) => {
        if (e.target.closest('.eye-btn')) return;
        selectPart(p.key);
        if (state.explodeTarget < 0.45 && p.key !== 'Case_Body' && p.key !== 'Case_Lid') {
          setExplodeTarget(0.85);
        }
      });
      row.querySelector('.eye-btn').addEventListener('click', (e) => {
        e.stopPropagation();
        const node = state.partNodes[p.key];
        if (!node) return;
        node.visible = !node.visible;
        e.currentTarget.classList.toggle('muted', !node.visible);
        row.classList.toggle('hidden-part', !node.visible);
      });
      list.appendChild(row);
    }
  }

  const hotspotEls = [];
  function buildHotspotsUI() {
    if (!hotspotLayer) return;
    hotspotLayer.innerHTML = '';
    hotspotEls.length = 0;
    PARTS.forEach((p, idx) => {
      const el = document.createElement('button');
      el.className = 'hotspot-dot';
      el.dataset.key = p.key;
      el.innerHTML = `<span class="hs-num">${idx + 1}</span><span class="hs-lbl">${p.tag}</span>`;
      el.addEventListener('click', () => selectPart(p.key));
      hotspotLayer.appendChild(el);
      hotspotEls.push({ part: p, el });
    });
  }

  function updateAutoBtn() {
    const b = document.getElementById('btnAuto');
    if (b) {
      b.classList.toggle('active', state.autoExplode);
      b.textContent = state.autoExplode ? '⏸ 暂停演示' : '▶ 自动循环爆炸';
    }
  }

  // Bind UI controls
  document.getElementById('explodeSlider')?.addEventListener('input', (e) => {
    state.autoExplode = false;
    updateAutoBtn();
    setExplodeTarget(Number(e.target.value) / 100);
  });
  document.getElementById('btnAuto')?.addEventListener('click', () => {
    state.autoExplode = !state.autoExplode;
    updateAutoBtn();
  });
  document.getElementById('btnXray')?.addEventListener('click', () => setXray(!state.xray));
  document.getElementById('btnHotspots')?.addEventListener('click', (e) => {
    state.showHotspots = !state.showHotspots;
    e.currentTarget.classList.toggle('active', state.showHotspots);
    if (hotspotLayer) hotspotLayer.style.display = state.showHotspots ? 'block' : 'none';
  });
  document.querySelectorAll('.preset-btn').forEach((btn) => {
    btn.addEventListener('click', () => applyPreset(btn.dataset.preset));
  });

  // Cancel camera fly on manual drag
  renderer.domElement.addEventListener('pointerdown', () => { state.camAnim = null; });

  // Resize observer
  const onResize = () => {
    const w = container.clientWidth;
    const h = container.clientHeight;
    if (w === 0 || h === 0) return;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  };
  window.addEventListener('resize', onResize);

  // Animation Loop
  const tmpVec = new THREE.Vector3();
  const clock = new THREE.Clock();
  function animate() {
    requestAnimationFrame(animate);
    const dt = Math.min(clock.getDelta(), 0.05);

    if (state.autoExplode) {
      state.explodeTarget += dt * 0.28 * state.autoDir;
      if (state.explodeTarget >= 1.0) { state.explodeTarget = 1.0; state.autoDir = -1; }
      if (state.explodeTarget <= 0.0) { state.explodeTarget = 0.0; state.autoDir = 1; }
      setExplodeTarget(state.explodeTarget);
    }

    // Smooth ease interpolation for explosion
    state.explodeCurrent += (state.explodeTarget - state.explodeCurrent) * Math.min(1, dt * 8.5);
    const e = state.explodeCurrent;
    const ease = e < 0.5 ? 2 * e * e : 1 - Math.pow(-2 * e + 2, 2) / 2;

    for (const p of PARTS) {
      const node = state.partNodes[p.key];
      const base = state.basePos[p.key];
      if (!node || !base) continue;
      node.position.set(
        base.x + p.explode[0] * ease,
        base.y + p.explode[1] * ease,
        base.z + p.explode[2] * ease
      );
    }

    // Smooth camera flight
    if (state.camAnim) {
      state.camAnim.t = Math.min(1, state.camAnim.t + dt * 2.1);
      const t = 1 - Math.pow(1 - state.camAnim.t, 3);
      camera.position.lerpVectors(state.camAnim.startPos, state.camAnim.endPos, t);
      controls.target.lerpVectors(state.camAnim.startTarget, state.camAnim.endTarget, t);
      if (state.camAnim.t >= 1) state.camAnim = null;
    }

    controls.update();
    renderer.render(scene, camera);

    // Project 3D Hotspots to screen space
    if (state.showHotspots && state.rootNode) {
      const w = container.clientWidth;
      const h = container.clientHeight;
      for (const item of hotspotEls) {
        const node = state.partNodes[item.part.key];
        if (!node || !node.visible) {
          item.el.style.opacity = '0';
          item.el.style.pointerEvents = 'none';
          continue;
        }
        tmpVec.set(...item.part.anchor);
        node.localToWorld(tmpVec);
        tmpVec.project(camera);
        if (tmpVec.z > 1) {
          item.el.style.opacity = '0';
          item.el.style.pointerEvents = 'none';
        } else {
          const sx = (tmpVec.x * 0.5 + 0.5) * w;
          const sy = (-tmpVec.y * 0.5 + 0.5) * h;
          item.el.style.transform = `translate(${sx}px, ${sy}px) translate(-50%, -50%)`;
          item.el.style.opacity = '1';
          item.el.style.pointerEvents = 'auto';
        }
      }
    }
  }
  animate();
}

// ===================== INTERACTIVE 2x4 PINOUT DIAGRAM =====================
function initPinoutExplorer() {
  const grid = document.getElementById('pinoutGrid');
  const detail = document.getElementById('pinoutDetail');
  if (!grid || !detail) return;
  grid.innerHTML = '';
  PINOUT_LEFT_HS.forEach((p, idx) => {
    const cell = document.createElement('button');
    cell.className = 'pin-cell' + (idx === 1 ? ' active' : '');
    cell.innerHTML = `
      <span class="pin-idx">P${p.pin}</span>
      <span class="pin-pad ${p.pin === 1 ? 'sq' : ''}" style="border-color:${p.color};box-shadow:0 0 10px ${p.color}55"></span>
      <span class="pin-sig">${p.sig}</span>
      <span class="pin-gpio">${p.gpio}</span>
    `;
    const show = () => {
      grid.querySelectorAll('.pin-cell').forEach((c) => c.classList.remove('active'));
      cell.classList.add('active');
      detail.innerHTML = `
        <div class="pd-head">
          <span class="pd-chip" style="background:${p.color}22;color:${p.color};border-color:${p.color}66">Pin ${p.pin} · ${p.row}</span>
          <strong>${p.sig}</strong>
          <span class="pd-gpio">ProMicro 引脚：<code>${p.gpio}</code>（丝印 <code>${p.silk}</code>）</span>
        </div>
        <p>${p.role}</p>
      `;
    };
    cell.addEventListener('mouseenter', show);
    cell.addEventListener('click', show);
    grid.appendChild(cell);
    if (idx === 1) show();
  });
}

window.addEventListener('DOMContentLoaded', () => {
  initViewer();
  initPinoutExplorer();
});
