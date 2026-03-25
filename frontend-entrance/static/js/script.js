// --- 模組初始化區塊 ---
let domReady = false;
let bgReady = false;
let bgLoaded = false;
let jsonReady = false;
let cardData = [];

// WebAuthn options cache by username
window._webauthnOptionsCache = {};

window.base_path = window.location.origin; // 移除尾端斜線

// 函式名稱: tryRender
// 作用: 在資源全部就緒後觸發卡片渲染。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function tryRender() {
    if (domReady && bgReady && jsonReady && bgLoaded) {
        renderCards(cardData);
    }
}

// --- 卡片渲染區塊 ---
// 函式名稱: renderCards
// 作用: 依卡片資料建立畫面與點擊互動行為。
// 參數: cards (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function renderCards(cards) {
    const hand = document.getElementById("hand");
    const tooltip = document.getElementById("tooltip");
    const radius = 300;
    const angleStep = 20;

    cards.forEach((card, i) => {
        const angle = -angleStep * (cards.length - 1) / 2 + i * angleStep;

        const wrapper = document.createElement("div");
        wrapper.className = "card-wrapper";

        const cardDiv = document.createElement("div");
        cardDiv.className = "card";
        cardDiv.dataset.flip = card.flip ? "true" : "false";
        cardDiv.style.transform = `rotate(${angle}deg) translateY(-${radius}px) scale(${card.scale || 1})`;

        const cardInner = document.createElement("div");
        cardInner.className = "card-inner";

        const frontDiv = document.createElement("div");
        frontDiv.className = "card-front";

        const a = document.createElement("a");
        a.href = "#";
        a.dataset.link = card.link;   
        a.dataset.tooltip = card.tooltip;

        const img = document.createElement("img");
        img.src = card.src;
        img.alt = `card${i + 1}`;

        a.appendChild(img);
        frontDiv.appendChild(a);

        const backDiv = createCardBack(i);
        backDiv.classList.add("card-back");

        cardInner.appendChild(frontDiv);
        if (card.flip) cardInner.appendChild(backDiv);

        cardDiv.appendChild(cardInner);
        wrapper.appendChild(cardDiv);
        hand.appendChild(wrapper);

        setTooltipEvents(a, tooltip);

        cardDiv.addEventListener("click", (e) => {
            const target = e.target;
            if (target.tagName === "INPUT" || target.tagName === "BUTTON") return;
            e.preventDefault();
            e.stopPropagation();

            const allCards = document.querySelectorAll(".card");
            const allBackContents = document.querySelectorAll(".card-back-content");

            if (cardDiv.classList.contains("selected")) {
                if (cardDiv.dataset.flip === "true") {
                    const inner = cardDiv.querySelector(".card-inner");
                    if (inner) inner.classList.toggle("flip");
                    const content = cardDiv.querySelector(".card-back-content");
                    if (content) content.style.display = "flex";
                } else {
                    const link = cardDiv.querySelector("a");
                    if (link && link.dataset.link) {
                        const target = link.dataset.link;
                        permission_check(target);
                    }
                }
            } else {
                allCards.forEach(c => {
                    c.classList.remove("selected");
                    const innerC = c.querySelector(".card-inner");
                    if (innerC) innerC.classList.remove("flip");
                });
                allBackContents.forEach(c => c.style.display = "none");

                cardDiv.classList.add("selected");
            }
        });
    });
}
// --- 卡片背面創建區塊 ---
// 函式名稱: createCardBack
// 作用: 建立卡片背面的帳號輸入與註冊登入按鈕。
// 參數: i (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function createCardBack(i) {
    const backDiv = document.createElement("div");
    backDiv.className = "card-back";

    const backContent = document.createElement("div");
    backContent.className = "card-back-content";

    const input = document.createElement("input");
    input.type = "text";
    input.placeholder = "輸入使用者名稱";
    input.id = `username_${i}`;
    // 當使用者離開輸入框時，預先向後端取回 WebAuthn options（prefetch）
    input.addEventListener('blur', (e) => {
        const name = e.target.value && e.target.value.trim();
        if (name) {
            // 非同步預取，不阻塞 UI
            prefetchRegisterOptions(name);
        }
    });

    const buttonsDiv = document.createElement("div");
    buttonsDiv.className = "buttons";
    buttonsDiv.appendChild(createButton(null, "註冊", "register-btn", "handleRegister"));
    buttonsDiv.appendChild(createButton(null, "登入", "login-btn", "handleLogin"));

    backContent.appendChild(input);
    backContent.appendChild(buttonsDiv);
    backDiv.appendChild(backContent);

    return backDiv;
}
// --- 按鈕創建區塊 ---
// 函式名稱: createButton
// 作用: 建立按鈕並綁定對應點擊事件。
// 參數: href (any) - 函式輸入參數
//      text (any) - 函式輸入參數
//      className (any) - 函式輸入參數
//      onClickFnName = null (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function createButton(href, text, className, onClickFnName = null) {
    const btn = document.createElement("button");
    btn.textContent = text;
    btn.className = `button ${className}`;

    btn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();

        if (onClickFnName && typeof window[onClickFnName] === 'function') {
            window[onClickFnName](e);
        } else if (href) {
            window.location.href = href;
        }
    });

    return btn;
}
// --- 工具提示事件處理區塊 ---
// 函式名稱: setTooltipEvents
// 作用: 綁定 tooltip 顯示、移動與隱藏事件。
// 參數: element (any) - 函式輸入參數
//      tooltip (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function setTooltipEvents(element, tooltip) {
    element.addEventListener("mouseenter", () => {
        tooltip.textContent = element.dataset.tooltip;
        tooltip.style.display = "block";
    });
    element.addEventListener("mousemove", e => {
        tooltip.style.left = `${e.pageX + 15}px`;
        tooltip.style.top = `${e.pageY - 30}px`;
    });
    element.addEventListener("mouseleave", () => {
        tooltip.style.display = "none";
    });
}
// --- DOMContentLoaded 事件處理區塊 ---
document.addEventListener("DOMContentLoaded", () => {
    domReady = true;
    tryRender();
});
// 
document.addEventListener("click", (e) => {
    const isCard = e.target.closest(".card");
    const isBackContent = e.target.closest(".card-back-content");
    const allCards = document.querySelectorAll(".card");
    const allBackContents = document.querySelectorAll(".card-back-content");

    if (!isCard && !isBackContent) {
        allCards.forEach(c => {
            c.classList.remove("selected");
            const innerC = c.querySelector(".card-inner");
            if (innerC) innerC.classList.remove("flip");
        });
        allBackContents.forEach(c => c.style.display = "none");
    }
});
// 
const bg = document.querySelector(".background");
// 
if (bg.complete) {
    bgReady = true;
} else {
    bg.onload = () => {
        bgReady = true;
        tryRender();
    };
}

const mainBg = document.querySelector('.main-bg');
// 設定背景圖片的初始透明度
if (mainBg.complete) {
    mainBg.style.opacity = 1;
    bgLoaded = true;
    tryRender();
} else {
    mainBg.onload = () => {
        mainBg.style.opacity = 1;
        bgLoaded = true;
        tryRender();
    };
}

// 檢查是否已經重新載入過頁面
if (!sessionStorage.getItem("reloaded")) {
    sessionStorage.setItem("reloaded", "yes");
    window.location.reload();
}

// 載入卡片資料
fetch("static/data/cards.json")
    .then(res => res.json())
    .then(cardGroups => {
        if (LOGIN_LEVEL === 0) {
            if (cardGroups[0]) {
                cardData.push(...cardGroups[0]);
            }
        } else {
            for (let level = 1; level <= LOGIN_LEVEL; level++) {
                if (cardGroups[level]) {
                    cardData.push(...cardGroups[level]);
                }
            }
        }
        jsonReady = true;
        tryRender();
    });

// 函式名稱: sendRequest
// 作用: 呼叫後端 API 並統一處理 JSON 與錯誤回應。
// 參數: url (string) - 請求的路徑
//      method (string) - 請求的方法
//      data (object) - 請求的資料
// 回傳: response.json() - 後端回應的資料
async function sendRequest(url, method, data) {
    try {
        const response = await fetch(
            window.base_path + url, {
            method: method,
            headers: { "Content-Type": "application/json" },
            body: data ? JSON.stringify(data) : null,
            credentials: "include", // 這行是讓 cookie 可以傳送到後端
        });
        const text = await response.text();
        let result;

        try {
            result = JSON.parse(text);
        } catch {
            result = { error: "❌ 後端回傳非 JSON 格式", raw: text };
        }

        if (!response.ok) {
            result.error = result.error || `❌ 錯誤狀態碼 ${response.status}`;
        }

        return result;
    } catch (error) {
        return { error: "❌ 請求失敗：" + error.message };
    }
}

// 函式功能 : 處理註冊流程
// 函式名稱: handleRegister
// 作用: 執行 WebAuthn 註冊流程並送出憑證到後端。
// 參數: event (any) - 函式輸入參數
// 回傳: Promise<any> - 函式處理後的回傳資料

async function handleRegister(event) {
    event.preventDefault();
    event.stopPropagation();
    if (!ensureSecureWebAuthnContext()) return;
    const username = getUsernameFromEvent(event);
    // 取得使用者名稱
    if (!username) return alert("請先輸入使用者名稱");
    // 執行 WebAuthn 註冊流程
    console.log("開始註冊流程");
    try {
        // 向後端請求 WebAuthn 註冊選項
        const options = await sendRequest("/register-begin", "POST", { username });
        console.log("取得 options:", options);

        //
        // 判斷 options 是否 error
        if (options.error) {
            console.error("註冊錯誤:", options.error);

            
            alert("註冊失敗:" + options.error + "！\nMessage："+ options.message);
            return;
        }
        // 後端正確回應後，將 options 轉換為 WebAuthn API 可用的格式
        // WebAuthn 要求 ArrayBuffer；使用 .buffer 以確保型別為 ArrayBuffer
        options.publicKey.challenge = base64UrlToUint8Array(options.publicKey.challenge).buffer;
        options.publicKey.user.id = base64UrlToUint8Array(options.publicKey.user.id).buffer;
        console.log("轉換後的 options:", options);
        // credential 是 瀏覽器 API 運算後的憑證資訊
        // credential 是 瀏覽器 API 運算後的憑證資訊
        try {
            console.log("即將呼叫 navigator.credentials.create，確認為使用者手勢中");
            const credential = await navigator.credentials.create({ publicKey: options.publicKey });
            console.log("navigator.credentials.create 回傳 credential:", credential);

            // 顯示憑證資訊在網頁上
            console.log("將憑證資料傳送到後端");
            let store_credential = {
                username: username,
                credential: convertCredential(credential, navigator.userAgent)
            };
            // 將憑證資料組合起來傳送到後端
            console.log("store_credential:", store_credential);
            const result = await sendRequest("/register-end", "POST", store_credential);

            // 解析回傳資料是否有錯誤，有錯誤則顯示錯誤訊息
            if (result.error) {
                console.error("後端回覆資料錯誤:", result.error);
                alert("後端回覆資料錯誤，請看主控台");
                return;
            }

            console.log("註冊成功！請查看憑證資訊，接下來嘗試登入看看。");
            alert("註冊成功！請查看憑證資訊，接下來嘗試登入看看。");
        } catch (webauthnError) {
            console.error("WebAuthn create 錯誤:", webauthnError);

            // 如果是因為使用者手勢遺失（非允許），提供明確的重試按鈕讓使用者再次點擊觸發
            const msg = (webauthnError && webauthnError.name) ? webauthnError.name : (webauthnError && webauthnError.toString()) ;
            if (msg && (msg === 'NotAllowedError' || msg.includes('CredentialContainer request is not allowed'))) {
                showWebAuthnRetry(options.publicKey, username);
                return;
            }

            alert("WebAuthn create 錯誤，請查看主控台。錯誤: " + webauthnError);
            return;
        }
    } catch (error) {
        // 網路錯誤處理
        if (NetworkError(error)) {
            location.reload();
            return;
        }
        console.error("註冊過程失敗:", error);
        alert("註冊過程失敗，請看主控台");
        }
}

// 函式功能 : 處理登入流程
// 函式名稱: handleLogin
// 作用: 執行 WebAuthn 登入流程並送出 assertion 到後端。
// 參數: event (any) - 函式輸入參數
// 回傳: Promise<any> - 函式處理後的回傳資料

async function handleLogin(event) {
    event.preventDefault();
    event.stopPropagation();
    if (!ensureSecureWebAuthnContext()) return;
    const username = getUsernameFromEvent(event);
    if (!username) return alert("請先輸入使用者名稱");
    try {
        // 第一步: 向後端確認使用者存在
        // 傳送使用者名稱到後端
        const options = await sendRequest("/login-begin", "POST", { username });
        // 取得回應後顯示在主控台
        console.log("後端回應:", options);

        if (options.error) {
            console.error("認證錯誤(後端回應 error):", options.error);
            alert("認證失敗(後端回應 error):" + options.error + "！");
            return;
        }
        // 如果後端回應沒有錯誤，則繼續執行下一步
        // 第二步: 從瀏覽器取得憑證
        console.log("2.後端回傳使用者資料再從瀏覽器取得憑證");
        // 轉換 base64url 字串為 Uint8Array 格式
        options.publicKey.challenge = base64UrlToUint8Array(options.publicKey.challenge);
        options.publicKey.allowCredentials = options.publicKey.allowCredentials.map((cred) => ({
            id: base64UrlToUint8Array(cred.id).buffer, // 轉換 base64url 字串為 ArrayBuffer
            type: cred.type,
        }));
        // 呼叫瀏覽器 API 認證憑證
        try {
            console.log("即將呼叫 navigator.credentials.get，確認為使用者手勢中");
            const credential = await navigator.credentials.get(options);
            console.log("瀏覽器已認證憑證:", credential);

            // 第三步: 將憑證傳給後端完成登入
            console.log("3.將憑證傳給後端完成登入");
            let verify_credential = {
                username: username,
                credential: convertCredential(credential, navigator.userAgent),
            };
            // 將認證結果傳送給後端進行驗證
            const verifyResult = await sendRequest("/login-end", "POST", verify_credential);

            // 顯示驗證結果
            console.log("登入驗證結果:", verifyResult);

            if (verifyResult.error) {
                console.error("登入驗證錯誤:", verifyResult.error);
                alert("登入驗證失敗:" + verifyResult.error + "！");
                return;
            }

            alert("成功登入！");
            try {
                const who = await sendRequest("/whoami", "GET");
                if (!who.error && who.username) {
                    location.reload();
                } else {
                    alert("成功登入，但 session 尚未建立，將嘗試重新整理頁面。");
                    location.reload();
                }
            } catch (e) {
                location.reload();
            }
        } catch (webauthnError) {
            console.error("WebAuthn get 錯誤:", webauthnError);
            alert("WebAuthn get 錯誤，請查看主控台。錯誤: " + webauthnError);
            return;
        }
        // （已在上方的 try 區塊完成登入傳送與處理，本區塊為重複且使用到未定義的 `credential`，已移除）

    } catch (error) {
        // 網路錯誤處理
        if (NetworkError(error)) {
            location.reload();
            return;
        }
        console.error("認證錯誤:", error);
        alert("認證失敗！");
        }
}

// 函式功能 : 從事件中取得使用者名稱
// 函式名稱: getUsernameFromEvent
// 作用: 從事件目標卡片中取得使用者名稱。
// 參數: event (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function getUsernameFromEvent(event) {
    const card = event.target.closest(".card");
    if (!card) return null;
    const input = card.querySelector("input[type='text']");
    return input ? input.value.trim() : null;
}

// 函式名稱: base64UrlToUint8Array
// 作用: 將 Base64URL 字串轉換為 Uint8Array。
// 參數: base64 (string) - base64url 字串
// 回傳: Uint8Array - 轉換後位元組陣列
function base64UrlToUint8Array(base64) {
    const binary = atob(base64.replace(/_/g, '/').replace(/-/g, '+'));  //Base64 修正
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
        bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
}

// 預取 register options 並存入快取
// 函式名稱: prefetchRegisterOptions
// 作用: 預先向後端取得並快取註冊 options。
// 參數: username (any) - 函式輸入參數
// 回傳: Promise<any> - 函式處理後的回傳資料

async function prefetchRegisterOptions(username) {
    if (!username) return;
    try {
        const res = await sendRequest('/register-begin', 'POST', { username });
        if (res && !res.error && res.publicKey) {
            // 轉換需要的欄位為 ArrayBuffer
            try {
                const pub = res.publicKey;
                pub.challenge = base64UrlToUint8Array(pub.challenge).buffer;
                pub.user.id = base64UrlToUint8Array(pub.user.id).buffer;
                if (Array.isArray(pub.allowCredentials)) {
                    pub.allowCredentials = pub.allowCredentials.map(c => ({
                        id: base64UrlToUint8Array(c.id).buffer,
                        type: c.type,
                    }));
                }
                // 存入快取
                window._webauthnOptionsCache[username] = pub;
                console.log('已預取並快取 WebAuthn options for', username);
            } catch (err) {
                console.error('解析 PDP options 失敗:', err);
            }
        } else {
            console.warn('預取 register-begin 失敗:', res);
        }
    } catch (err) {
        console.error('預取 register-begin 發生錯誤:', err);
    }
}

// 如果是 ios-safari 將憑證轉換為 JSON 格式 否則直接使用
// 函式名稱: convertCredential
// 作用: 依瀏覽器型態轉換憑證資料格式。
// 參數: credential (any) - 函式輸入參數
//      useragent (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function convertCredential(credential, useragent) {
    let check_ios = /iP(ad|hone|od).+Version\/[\d.]+.*Safari/i.test(navigator.userAgent);
    let credential_JSON = null;
    if (check_ios === true) { credential_JSON = credentialToJSON(credential); }
    else { credential_JSON = credential; }
    return credential_JSON;
}

// 函式名稱: NetworkError
// 作用: 判斷是否為網路錯誤並回傳布林結果。
// 參數: message (string) - 錯誤訊息
// 回傳: boolean - 是否屬於網路錯誤
function NetworkError(message) {
    const error = message.toString();
    if (error.includes("NetworkError")) {
        alert("網路錯誤，請檢查網路連線！");
        return true;
    }
    return false;
}

// 函式名稱: ensureSecureWebAuthnContext
// 作用: 確保 WebAuthn 在安全內容下執行；不安全時導向 HTTPS。
// 參數: 無
// 回傳: boolean - 是否可繼續執行 WebAuthn
function ensureSecureWebAuthnContext() {
    const host = window.location.hostname;
    const isLocalhost = host === "localhost" || host === "127.0.0.1";
    const secure = window.isSecureContext || window.location.protocol === "https:" || isLocalhost;
    if (secure) return true;

    try {
        const httpsUrl = new URL(window.location.href);
        httpsUrl.protocol = "https:";
        if (httpsUrl.port === "30090") httpsUrl.port = "30443";
        if (httpsUrl.port === "80") httpsUrl.port = "443";
        alert("目前是非 HTTPS 環境，WebAuthn 無法使用，將自動跳轉到 HTTPS。");
        window.location.href = httpsUrl.toString();
    } catch (err) {
        alert("目前是非 HTTPS 環境，請改用 HTTPS 後再重試註冊/登入。");
    }
    return false;
}

let isCheckingPermission = false;
// 函式名稱: permission_check
// 作用: 向後端檢查目標資源授權並處理跳轉。
// 參數: target (string) - 目標 URL
// 回傳: void - 以視窗跳轉或提示訊息呈現結果
function permission_check(target) {
    if (isCheckingPermission) return;
    isCheckingPermission = true;

    if (!target) {
        alert("❌ 無效的目標 URL");
        isCheckingPermission = false;
        return;
    }

    console.log("🔍 檢查權限，目標 URL:", target);
    fetch("/check_permission", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        credentials: "include",  // ✅ 要帶上 cookie 給 PEP
        body: JSON.stringify({ target: target })
    })
    .then(async res => {
        const data = await res.json(); // ✅ 總是解析回傳 JSON，不管狀態碼是不是 200

        if (res.ok) {
            if (data.allow) {
                console.log("✅ 允許跳轉，開啟目標頁面");
                window.open(data.target, "_blank");
            } else {
                alert("❌ PDP 拒絕\n原因：" + (data.message || "未提供"));
            }
        } else {
            // ❌ 雖然錯誤但有回傳 JSON（例如權限不足）
            console.warn("⚠️ PDP 回應：", data.message);
            alert("⚠️ PDP 回應\n原因：" + (data.message || "未知"));
        }
    })
    .catch(err => {
        console.error("🔴 權限檢查錯誤:", err);
        alert("⚠️ 發生錯誤，請稍後再試");
    })
    .finally(() => {
        isCheckingPermission = false;
    });
}





window.sendRequest = sendRequest;
window.handleRegister = handleRegister;
window.handleLogin = handleLogin;
window.getUsernameFromEvent = getUsernameFromEvent;
window.base64UrlToUint8Array = base64UrlToUint8Array;
window.convertCredential = convertCredential;
window.NetworkError = NetworkError;
window.permission_check = permission_check;

// 顯示一個小的重試按鈕，讓使用者以新的手勢觸發 WebAuthn
// 函式名稱: showWebAuthnRetry
// 作用: 顯示重試視窗並以使用者手勢重新執行註冊。
// 參數: publicKeyOptions (any) - 函式輸入參數
//      username (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function showWebAuthnRetry(publicKeyOptions, username) {
    // 移除已存在的 overlay
    const existing = document.getElementById('webauthn-retry-overlay');
    if (existing) existing.remove();

    const overlay = document.createElement('div');
    overlay.id = 'webauthn-retry-overlay';
    overlay.style.position = 'fixed';
    overlay.style.left = 0;
    overlay.style.top = 0;
    overlay.style.right = 0;
    overlay.style.bottom = 0;
    overlay.style.background = 'rgba(0,0,0,0.4)';
    overlay.style.display = 'flex';
    overlay.style.alignItems = 'center';
    overlay.style.justifyContent = 'center';
    overlay.style.zIndex = 9999;

    const box = document.createElement('div');
    box.style.background = '#fff';
    box.style.padding = '20px';
    box.style.borderRadius = '8px';
    box.style.maxWidth = '90%';
    box.style.textAlign = 'center';

    const p = document.createElement('p');
    p.textContent = '註冊需要再次點擊以啟動憑證裝置，請按下「再次嘗試」並依照提示操作。';

    const btn = document.createElement('button');
    btn.textContent = '再次嘗試';
    btn.className = 'button';
    btn.style.margin = '10px';

    const cancel = document.createElement('button');
    cancel.textContent = '取消';
    cancel.className = 'button';
    cancel.style.margin = '10px';

    btn.addEventListener('click', async (e) => {
        e.preventDefault();
        try {
            overlay.remove();
            console.log('使用者手勢：再次呼叫 navigator.credentials.create');
            const cred = await navigator.credentials.create({ publicKey: publicKeyOptions });
            console.log('再次嘗試獲得的 credential:', cred);
            const store_credential = { username: username, credential: convertCredential(cred, navigator.userAgent) };
            const result = await sendRequest('/register-end', 'POST', store_credential);
            if (result.error) {
                alert('後端回覆錯誤：' + result.error);
                return;
            }
            alert('註冊成功');
        } catch (err) {
            console.error('再次嘗試 WebAuthn 失敗：', err);
            alert('再次嘗試失敗，請查看主控台');
        }
    });

    cancel.addEventListener('click', () => overlay.remove());

    box.appendChild(p);
    box.appendChild(btn);
    box.appendChild(cancel);
    overlay.appendChild(box);
    document.body.appendChild(overlay);
}
