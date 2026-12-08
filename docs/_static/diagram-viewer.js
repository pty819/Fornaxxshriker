function addDiagramViewer(image) {
    const padding = 16;
    const maxZoom = 8;
    const aspectRatio = image.naturalWidth / image.naturalHeight;
    let zoom = 1;
    let drag;

    const viewer = document.createElement("div");
    viewer.className = "diagram-viewer";

    const toolbar = document.createElement("div");
    toolbar.className = "diagram-toolbar";
    toolbar.setAttribute("role", "group");
    toolbar.setAttribute("aria-label", "框图缩放");

    const viewport = document.createElement("div");
    viewport.className = "diagram-viewport";
    viewport.tabIndex = 0;
    viewport.setAttribute("role", "region");
    viewport.setAttribute("aria-label", [
        image.alt,
        "按加号或减号缩放，方向键平移，0 复位",
    ].filter(Boolean).join("。"));

    const stage = document.createElement("div");
    stage.className = "diagram-stage";

    const status = document.createElement("output");
    status.setAttribute("aria-label", "缩放比例");
    const zoomOut = makeButton("−", "缩小", () => changeZoom(zoom / 1.25));
    const zoomIn = makeButton("+", "放大", () => changeZoom(zoom * 1.25));
    const reset = makeButton("复位", "适应窗口", () => changeZoom(1));
    toolbar.append(zoomOut, status, zoomIn, reset);
    viewport.append(stage);
    viewer.append(toolbar, viewport);
    image.replaceWith(viewer);
    image.draggable = false;
    stage.append(image);

    function makeButton(text, label, action) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = text;
        button.setAttribute("aria-label", label);
        button.title = label;
        button.addEventListener("click", action);
        return button;
    }

    function layout() {
        const width = viewport.clientWidth;
        const height = viewport.clientHeight;
        const fitWidth = Math.max(1, Math.min(
            width - padding * 2,
            (height - padding * 2) * aspectRatio,
        ));
        const imageWidth = fitWidth * zoom;
        const imageHeight = imageWidth / aspectRatio;

        image.style.width = `${imageWidth}px`;
        image.style.height = `${imageHeight}px`;
        stage.style.width = `${Math.max(width, Math.ceil(imageWidth + padding * 2))}px`;
        stage.style.height = `${Math.max(height, Math.ceil(imageHeight + padding * 2))}px`;
        viewport.classList.toggle("is-zoomed", zoom > 1);
        status.value = `${Math.round(zoom * 100)}%`;
        zoomOut.setAttribute("aria-disabled", String(zoom === 1));
        zoomIn.setAttribute("aria-disabled", String(zoom === maxZoom));
    }

    function changeZoom(nextZoom, x = viewport.clientWidth / 2, y = viewport.clientHeight / 2) {
        nextZoom = Math.min(maxZoom, Math.max(1, nextZoom));
        if (nextZoom === zoom) {
            return false;
        }

        const relativeX = (viewport.scrollLeft + x - image.offsetLeft) / image.offsetWidth;
        const relativeY = (viewport.scrollTop + y - image.offsetTop) / image.offsetHeight;
        zoom = nextZoom;
        layout();
        viewport.scrollLeft = zoom === 1 ? 0 : image.offsetLeft + relativeX * image.offsetWidth - x;
        viewport.scrollTop = zoom === 1 ? 0 : image.offsetTop + relativeY * image.offsetHeight - y;
        return true;
    }

    viewport.addEventListener("wheel", (event) => {
        if (event.ctrlKey || event.metaKey || !event.deltaY) {
            return;
        }
        const bounds = viewport.getBoundingClientRect();
        const factor = event.deltaY < 0 ? 1.15 : 1 / 1.15;
        if (changeZoom(zoom * factor, event.clientX - bounds.left, event.clientY - bounds.top)) {
            event.preventDefault();
        }
    }, { passive: false });

    viewport.addEventListener("keydown", (event) => {
        if (event.ctrlKey || event.metaKey || event.altKey) {
            return;
        }
        switch (event.key) {
            case "+":
            case "=":
                changeZoom(zoom * 1.25);
                break;
            case "-":
                changeZoom(zoom / 1.25);
                break;
            case "0":
                changeZoom(1);
                break;
            default:
                return;
        }
        event.preventDefault();
    });

    viewport.addEventListener("pointerdown", (event) => {
        if (zoom === 1 || !event.isPrimary || event.button !== 0) {
            return;
        }
        drag = {
            id: event.pointerId,
            x: event.clientX,
            y: event.clientY,
            left: viewport.scrollLeft,
            top: viewport.scrollTop,
        };
        viewport.setPointerCapture(drag.id);
        viewport.classList.add("is-dragging");
    });

    viewport.addEventListener("pointermove", (event) => {
        if (drag?.id === event.pointerId) {
            viewport.scrollLeft = drag.left + drag.x - event.clientX;
            viewport.scrollTop = drag.top + drag.y - event.clientY;
        }
    });

    for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
        viewport.addEventListener(type, (event) => {
            if (drag?.id === event.pointerId) {
                drag = undefined;
                viewport.classList.remove("is-dragging");
            }
        });
    }

    layout();
    new ResizeObserver(layout).observe(viewport);
}

for (const image of document.querySelectorAll('img[src*="_images/"]')) {
    if (image.closest("a, p, .diagram-viewer")) {
        continue;
    }
    if (image.naturalWidth) {
        addDiagramViewer(image);
    } else {
        image.addEventListener("load", () => addDiagramViewer(image), { once: true });
    }
}
