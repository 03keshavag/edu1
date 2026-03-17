function generateVideo() {
    let topic = document.getElementById("topic").value;
    let status = document.getElementById("status");
    let video = document.getElementById("videoPlayer");
    let loader = document.getElementById("loader");

    if (!topic) {
        alert("Enter a topic!");
        return;
    }

    status.innerText = "⚙️ Rendering animation... (10–30 sec)";
    loader.classList.remove("hidden");
    video.style.display = "none";

    fetch("/generate", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ topic: topic })
    })
    .then(res => res.json())
    .then(data => {

        loader.classList.add("hidden");

        if (data.error) {
            status.innerText = "❌ " + data.error;
            return;
        }

        status.innerText = "✅ Video Ready!";
        video.style.display = "block";

        video.src = data.video_url + "?t=" + new Date().getTime();
        video.load();
        video.play();
    })
    .catch(err => {
        loader.classList.add("hidden");
        status.innerText = "❌ Error generating video";
        console.error(err);
    });
}