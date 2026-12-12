import {
  BufferGeometry, Group, LineBasicMaterial, LineLoop, Mesh, MeshBasicMaterial,
  OctahedronGeometry, PerspectiveCamera, Scene, Vector3, WebGLRenderer,
} from 'three';

export function mountOrbit(container) {
  const renderer = new WebGLRenderer({ alpha: true, antialias: true });
  const scene = new Scene();
  const camera = new PerspectiveCamera(35, 1, 0.1, 100);
  const system = new Group();
  const marker = new OctahedronGeometry(0.11);
  camera.position.z = 8.8;
  scene.add(system);

  const rings = [0xcef193, 0x92d8b5, 0xe9f9e9].map((color, index) => {
    const ring = new Group();
    const radius = 1.77 + index * 0.18;
    const points = Array.from({ length: 96 }, (_, i) => {
      const angle = i * Math.PI / 48;
      return new Vector3(Math.cos(angle) * radius, Math.sin(angle) * radius, 0);
    });
    const curve = new LineLoop(
      new BufferGeometry().setFromPoints(points),
      new LineBasicMaterial({ color, transparent: true, opacity: 0.62 }),
    );
    const node = new Mesh(marker, new MeshBasicMaterial({ color }));
    ring.rotation.set(0.45 + index * 0.63, index * 0.37 - 0.52, index * 1.1);
    ring.add(curve, node);
    system.add(ring);
    return { radius, node };
  });

  function draw(time) {
    const seconds = time / 1000;
    system.rotation.y = Math.sin(seconds * 0.45) * 0.32;
    system.rotation.z = seconds * 0.09;
    for (const [index, { radius, node }] of rings.entries()) {
      const angle = seconds * (0.8 - index * 0.13) + index * 2.1;
      node.position.set(Math.cos(angle) * radius, Math.sin(angle) * radius, 0);
      node.rotation.set(seconds, seconds * 0.8, 0);
    }
    renderer.render(scene, camera);
  }

  function fit() {
    const { clientWidth: width, clientHeight: height } = container;
    if (!width || !height) return;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.position.z = Math.max(8.8, 8.8 / camera.aspect);
    camera.updateProjectionMatrix();
  }

  let running = false;
  let time = 0;
  let lastFrame;
  const observer = new ResizeObserver(fit);
  const parent = container.parentElement;
  const canvas = renderer.domElement;
  container.append(canvas);

  function onFrame(now) {
    if (lastFrame !== undefined) time += now - lastFrame;
    lastFrame = now;
    draw(time);
  }

  function pause() {
    if (!running) return;
    running = false;
    lastFrame = undefined;
    renderer.setAnimationLoop(null);
    observer.disconnect();
    parent.classList.remove('has-orbit');
    container.hidden = true;
  }

  canvas.addEventListener('webglcontextlost', (event) => {
    event.preventDefault();
    pause();
  });

  return {
    play() {
      if (running || renderer.getContext().isContextLost()) return;
      running = true;
      container.hidden = false;
      parent.classList.add('has-orbit');
      fit();
      observer.observe(container);
      renderer.setAnimationLoop(onFrame);
    },
    pause,
  };
}
