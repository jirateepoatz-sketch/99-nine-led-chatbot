async function saveFaq() {
    const keywords = document.getElementById("keywords").value.trim();
    const answer = document.getElementById("answer").value.trim();
    const result = document.getElementById("result");

    result.innerText = "กำลังบันทึก...";

    try {
        const response = await fetch("/save-faq", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                keywords: keywords,
                answer: answer
            })
        });

        const data = await response.json();
        result.innerText = data.message;

        if (data.success) {
            document.getElementById("answer").value = "";
        }
    } catch (error) {
        result.innerText = "ระบบบันทึกไม่สำเร็จ กรุณาลองใหม่อีกครั้ง";
    }
}
