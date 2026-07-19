// Three.js 3D Viewer for parametric STL solid models
let scene, camera, renderer, controls;
let activeMesh = null;

function init3DViewport() {
    const container = document.getElementById("3d-viewport");
    if (!container) return;

    // Create scene
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0a0f);

    // Create camera
    camera = new THREE.PerspectiveCamera(45, container.clientWidth / container.clientHeight, 0.1, 1000);
    camera.position.set(100, 100, 150);

    // Create renderer
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    renderer.shadowMap.enabled = true;
    container.appendChild(renderer.domElement);

    // Create Orbit Controls
    controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.05;

    // Add lighting
    const ambientLight = new THREE.AmbientLight(0x404040, 1.5);
    scene.add(ambientLight);

    const dirLight1 = new THREE.DirectionalLight(0xffffff, 0.8);
    dirLight1.position.set(100, 200, 100);
    dirLight1.castShadow = true;
    scene.add(dirLight1);

    const dirLight2 = new THREE.DirectionalLight(0xa5b4fc, 0.5); // Indigo tinted light
    dirLight2.position.set(-100, -200, -100);
    scene.add(dirLight2);

    // Grid helper
    const gridHelper = new THREE.GridHelper(200, 50, 0x4f46e5, 0x1e1b4b);
    gridHelper.position.y = -25;
    scene.add(gridHelper);

    // Window resizing handler
    window.addEventListener("resize", onWindowResize);

    // Start animation loop
    animate();
}

function animate() {
    requestAnimationFrame(animate);
    if (controls) controls.update();
    if (renderer && scene && camera) renderer.render(scene, camera);
}

function onWindowResize() {
    const container = document.getElementById("3d-viewport");
    if (!container || !camera || !renderer) return;
    camera.aspect = container.clientWidth / container.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight);
}

function loadSTLModel(stlUrl) {
    if (!scene) return;
    
    // Log loading action
    logToTerminal("Loading 3D mesh into viewport...", "info");

    const loader = new THREE.STLLoader();
    loader.load(
        stlUrl,
        function (geometry) {
            // Remove previous mesh
            if (activeMesh) {
                scene.remove(activeMesh);
            }

            // Create material with metallic look
            const material = new THREE.MeshStandardMaterial({
                color: 0x94a3b8, // Steel gray
                metalness: 0.6,
                roughness: 0.4,
                flatShading: true
            });

            const mesh = new THREE.Mesh(geometry, material);
            
            // Adjust geometry position to center
            geometry.computeBoundingBox();
            const boundingBox = geometry.boundingBox;
            const center = new THREE.Vector3();
            boundingBox.getCenter(center);
            mesh.position.sub(center); // Translate local coordinates
            
            activeMesh = new THREE.Group();
            activeMesh.add(mesh);
            scene.add(activeMesh);

            // Re-center camera based on geometry bounds
            const size = new THREE.Vector3();
            boundingBox.getSize(size);
            const maxDim = Math.max(size.x, size.y, size.z);
            const fov = camera.fov * (Math.PI / 180);
            let cameraZ = Math.abs(maxDim / 4 * Math.tan(fov * 2));
            cameraZ *= 2.5; // Offset multiplier for perspective padding
            
            camera.position.set(cameraZ, cameraZ, cameraZ);
            camera.lookAt(new THREE.Vector3(0, 0, 0));
            controls.target.set(0, 0, 0);
            
            logToTerminal("3D CAD viewport updated successfully.", "info");
        },
        function (xhr) {
            // Progress log if desired
        },
        function (error) {
            logToTerminal("Error loading 3D model STL: " + error, "error");
        }
    );
}

// Reset Camera Button
document.getElementById("btn-reset-cam")?.addEventListener("click", () => {
    if (controls) {
        camera.position.set(100, 100, 150);
        controls.target.set(0, 0, 0);
        controls.update();
        logToTerminal("Camera position reset.", "system");
    }
});

// Initialize viewport on load
window.addEventListener("DOMContentLoaded", init3DViewport);
