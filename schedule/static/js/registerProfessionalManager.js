document.addEventListener("DOMContentLoaded", () => {
    const div = document.querySelector("#professional")
    div.style.display = "none"
    document.querySelector("#is_professional").addEventListener("click", () => {
        div.style.display = "block"
    })
    document.querySelector("#client").addEventListener("click", () => {
        div.style.display = "none"
    })
})