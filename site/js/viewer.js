import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const canvas = document.querySelector("[data-viewer]");
if (canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setClearColor(0xd5cfc3, 1);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(35, 1, 0.05, 200);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  scene.add(new THREE.AmbientLight(0xffffff, 0.65));
  const sun = new THREE.DirectionalLight(0xfff4e5, 1.4);
  sun.position.set(8, 14, 6);
  scene.add(sun);
  const fill = new THREE.DirectionalLight(0xd5e4ea, 0.45);
  fill.position.set(-6, 4, -4);
  scene.add(fill);

  const resize = () => {
    const width = canvas.clientWidth || canvas.parentElement.clientWidth;
    const height = canvas.clientHeight || 520;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  resize();
  window.addEventListener("resize", resize);

  const loader = new GLTFLoader();
  loader.load(canvas.dataset.src, (gltf) => {
    const model = gltf.scene;
    scene.add(model);
    document.querySelectorAll("[data-node]").forEach((box) => {
      box.addEventListener("change", () => {
        model.traverse((obj) => {
          if (obj.name === box.dataset.node) obj.visible = box.checked;
        });
      });
    });
    const box = new THREE.Box3().setFromObject(model);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    controls.target.copy(center);
    const radius = Math.max(size.x, size.y, size.z);
    camera.position.set(center.x + radius * 0.9, center.y + radius * 0.55, center.z + radius * 1.15);
    camera.lookAt(center);
  });

  const frame = () => {
    controls.update();
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  };
  frame();
}
