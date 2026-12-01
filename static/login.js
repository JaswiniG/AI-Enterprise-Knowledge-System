let video = null;
let faceStream = null;
let faceRecognitionRunning = false;


/* ==============================
   NORMAL LOGIN
================================ */

function login() {

    const username =
        document.getElementById("username").value.trim();

    const password =
        document.getElementById("password").value.trim();

    const error =
        document.getElementById("error");

    error.textContent = "";

    if (username === "" || password === "") {

        error.textContent =
            "Please enter username and password.";

        return;
    }

    localStorage.setItem("username", username);

    localStorage.setItem(
        "loginTime",
        new Date().toLocaleString()
    );

    localStorage.setItem(
        "loginMethod",
        "Username & Password"
    );

    alert(
        "Login Successful! Welcome " + username
    );

    window.location.href = "dashboard.html";
}


/* ==============================
   SHOW PASSWORD
================================ */

function showPassword() {

    const password =
        document.getElementById("password");

    const icon =
        document.querySelector(".input-box .fa-eye");

    if (password.type === "password") {

        password.type = "text";

        icon.classList.remove("fa-eye");
        icon.classList.add("fa-eye-slash");

    } else {

        password.type = "password";

        icon.classList.remove("fa-eye-slash");
        icon.classList.add("fa-eye");
    }
}


/* ==============================
   FORGOT PASSWORD
================================ */

function forgotPassword() {

    alert(
        "Please contact your Enterprise AI administrator to reset your password."
    );
}


/* ==============================
   SSO LOGIN
================================ */

function ssoLogin() {

    localStorage.setItem(
        "username",
        "SSO User"
    );

    localStorage.setItem(
        "loginTime",
        new Date().toLocaleString()
    );

    localStorage.setItem(
        "loginMethod",
        "SSO"
    );

    alert("SSO Login Successful!");

    window.location.href =
        "dashboard.html";
}


/* ==============================
   LOAD FACE MODELS
================================ */

async function loadFaceModels() {

    const MODEL_URL =
        "https://cdn.jsdelivr.net/npm/@vladmandic/face-api/model/";

    try {

        document.getElementById("faceStatus").textContent =
            "Loading face recognition AI...";

        await faceapi.nets.tinyFaceDetector.loadFromUri(
            MODEL_URL
        );

        document.getElementById("faceStatus").textContent =
            "AI ready. Starting camera...";

        return true;

    } catch (error) {

        console.error(error);

        document.getElementById("faceStatus").textContent =
            "Unable to load face recognition model.";

        return false;
    }
}


/* ==============================
   START FACE RECOGNITION
================================ */

async function startFaceRecognition() {

    const cameraBox =
        document.getElementById("cameraBox");

    const status =
        document.getElementById("faceStatus");

    const button =
        document.getElementById("startFaceButton");

    cameraBox.style.display = "block";

    button.disabled = true;

    button.innerHTML =
        '<i class="fa-solid fa-spinner fa-spin"></i> Starting...';


    /* Load AI */

    const modelsLoaded =
        await loadFaceModels();

    if (!modelsLoaded) {

        button.disabled = false;

        button.innerHTML =
            '<i class="fa-solid fa-camera"></i> Try Again';

        return;
    }


    /* Camera permission */

    try {

        faceStream =
            await navigator.mediaDevices.getUserMedia({
                video: {
                    width: 640,
                    height: 480,
                    facingMode: "user"
                },
                audio: false
            });

        video =
            document.getElementById("video");

        video.srcObject =
            faceStream;

        faceRecognitionRunning = true;

        status.textContent =
            "Look directly at the camera...";

        status.className =
            "face-status";

        button.innerHTML =
            '<i class="fa-solid fa-face-smile"></i> Face Scanner Active';


        video.onloadedmetadata = () => {

            detectFace();

        };

    } catch (error) {

        console.error(error);

        status.textContent =
            "Camera permission denied or camera unavailable.";

        status.className =
            "face-status face-login-error";

        button.disabled = false;

        button.innerHTML =
            '<i class="fa-solid fa-camera"></i> Try Again';
    }
}


/* ==============================
   DETECT FACE
================================ */

async function detectFace() {

    if (!faceRecognitionRunning) {
        return;
    }

    if (!video) {
        return;
    }

    const status =
        document.getElementById("faceStatus");

    try {

        const detection =
            await faceapi.detectSingleFace(
                video,
                new faceapi.TinyFaceDetectorOptions({
                    inputSize: 320,
                    scoreThreshold: 0.5
                })
            );


        if (detection) {

            const confidence =
                Math.round(
                    detection.score * 100
                );

            status.innerHTML =
                `<i class="fa-solid fa-circle-check"></i>
                 Face detected (${confidence}% confidence)`;

            status.className =
                "face-status face-login-success";


            /* Stop scanner */

            faceRecognitionRunning = false;


            /* Save login information */

            localStorage.setItem(
                "username",
                "Face User"
            );

            localStorage.setItem(
                "loginTime",
                new Date().toLocaleString()
            );

            localStorage.setItem(
                "loginMethod",
                "Face Recognition"
            );


            setTimeout(() => {

                stopCamera();

                alert(
                    "Face detected! Login Successful."
                );

                window.location.href =
                    "dashboard.html";

            }, 1200);


            return;
        }


        status.innerHTML =
            '<i class="fa-solid fa-magnifying-glass"></i> Searching for face...';

    } catch (error) {

        console.error(error);

    }


    if (faceRecognitionRunning) {

        requestAnimationFrame(
            detectFace
        );
    }
}


/* ==============================
   STOP CAMERA
================================ */

function stopCamera() {

    faceRecognitionRunning = false;

    if (faceStream) {

        faceStream
            .getTracks()
            .forEach(track => track.stop());

        faceStream = null;
    }
}


/* ==============================
   PAGE EXIT
================================ */

window.addEventListener(
    "beforeunload",
    stopCamera
);