// ========== 微服務 API 設定 ==========
const servedFromTemplates = window.location.pathname.startsWith("/templates/");
const apiDefaults = servedFromTemplates
    ? {
          identity: "http://localhost:5001",
          webauthn: "http://localhost:5002",
          token: "http://localhost:5003",
      }
    : {
          identity: `${window.location.origin}/api/identity`,
          webauthn: `${window.location.origin}/api/webauthn`,
          token: `${window.location.origin}/api/token`,
      };

window.API = window.API || apiDefaults;

// 函式名稱: sendRequest
// 作用: 呼叫後端 API 並統一處理 JSON 與錯誤回應。
// 參數: url (any) - 函式輸入參數
//      method (any) - 函式輸入參數
//      data (any) - 函式輸入參數
// 回傳: Promise<any> - 函式處理後的回傳資料

async function sendRequest(url, method, data) {
    try {
        const response = await fetch(url, {
            method: method,
            headers: { "Content-Type": "application/json" },
            body: data !== undefined ? JSON.stringify(data) : null,
            credentials: "include",
        });

        const text = await response.text();
        let result;

        try {
            result = text ? JSON.parse(text) : {};
        } catch {
            result = { error: "後端回傳非 JSON 格式", raw: text };
        }

        if (!response.ok) {
            result.error = result.error || `錯誤狀態碼 ${response.status}`;
        }

        return result;
    } catch (error) {
        return { error: `請求失敗：${error.message}` };
    }
}

// 函式名稱: base64UrlToUint8Array
// 作用: 將 Base64URL 字串轉換為 Uint8Array。
// 參數: base64 (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function base64UrlToUint8Array(base64) {
    const normalized = base64.replace(/_/g, "/").replace(/-/g, "+");
    const padding = "=".repeat((4 - (normalized.length % 4)) % 4);
    const binary = atob(normalized + padding);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
        bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
}

// 函式名稱: uint8ArrayToBase64Url
// 作用: 將 Uint8Array 轉換為 Base64URL 字串。
// 參數: uint8Array (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function uint8ArrayToBase64Url(uint8Array) {
    const binaryString = String.fromCharCode(...uint8Array);
    return btoa(binaryString).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function arrayBufferToBase64(buffer) {
    if (!buffer || !(buffer instanceof ArrayBuffer) || buffer.byteLength === 0) return "";
    let binary = "";
    const bytes = new Uint8Array(buffer);
    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
}

// 函式名稱: arrayBufferToBase64Url
// 作用: 將 ArrayBuffer 轉換為 Base64URL 字串。
// 參數: buffer (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function arrayBufferToBase64Url(buffer) {
    if (!buffer || !(buffer instanceof ArrayBuffer) || buffer.byteLength === 0) return "";
    const bytes = new Uint8Array(buffer);
    return uint8ArrayToBase64Url(bytes);
}

// 函式名稱: showMessage
// 作用: 顯示訊息。
// 參數: elementId (any) - 函式輸入參數
//      message (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function showMessage(elementId, message) {
    const target = document.getElementById(elementId);
    if (target) target.textContent = message;
}

// 函式名稱: appendMessage
// 作用: 追加一筆訊息到畫面輸出區。
// 參數: elementId (any) - 函式輸入參數
//      message (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function appendMessage(elementId, message) {
    const target = document.getElementById(elementId);
    if (target) target.textContent += message;
}

// 函式名稱: NetworkError
// 作用: 判斷是否為網路錯誤並回傳布林結果。
// 參數: message (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function NetworkError(message) {
    const error = message.toString();
    if (error.includes("NetworkError")) {
        alert("網路錯誤，請檢查網路連線。");
        return true;
    }
    return false;
}

// 函式名稱: hashPassword
// 作用: 將輸入密碼雜湊後回傳摘要字串。
// 參數: password (any) - 函式輸入參數
// 回傳: Promise<any> - 函式處理後的回傳資料

async function hashPassword(password) {
    const encoder = new TextEncoder();
    const data = encoder.encode(password);
    const hashBuffer = await crypto.subtle.digest("SHA-256", data);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    const hashHex = hashArray.map((byte) => byte.toString(16).padStart(2, "0")).join("");
    return hashHex;
}

// 函式名稱: credentialToJSON
// 作用: 將 WebAuthn 憑證物件遞迴轉為可序列化 JSON。
// 參數: credential (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function credentialToJSON(credential) {
    if (!credential) return null;

    const payload = Object.assign({}, credential);
    payload.authenticatorAttachment = credential.authenticatorAttachment || null;
    payload.clientExtensionResults = credential.getClientExtensionResults
        ? credential.getClientExtensionResults()
        : {};
    payload.id = credential.id || "";
    payload.rawId = credential.rawId ? arrayBufferToBase64Url(credential.rawId) : "";

    const response = credential.response || {};
    payload.response = {};

    if (response.attestationObject) {
        payload.response.attestationObject = arrayBufferToBase64Url(response.attestationObject);
    }
    if (response.authenticatorData) {
        payload.response.authenticatorData = arrayBufferToBase64Url(response.authenticatorData);
    }
    if (response.clientDataJSON) {
        payload.response.clientDataJSON = arrayBufferToBase64Url(response.clientDataJSON);
    }
    if (response.signature) {
        payload.response.signature = arrayBufferToBase64Url(response.signature);
    }
    if (response.publicKey) {
        payload.response.publicKey = arrayBufferToBase64Url(response.publicKey);
    }
    if (response.userHandle) {
        payload.response.userHandle = arrayBufferToBase64Url(response.userHandle);
    }
    if (Array.isArray(response.transports)) {
        payload.response.transports = response.transports;
    }

    payload.type = credential.type || "public-key";
    return payload;
}

// 函式名稱: convertCredential
// 作用: 依瀏覽器型態轉換憑證資料格式。
// 參數: credential (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function convertCredential(credential) {
    return credentialToJSON(credential);
}

function getRandomColor() {
    const letters = "0123456789ABCDEF";
    let color = "#";
    for (let i = 0; i < 6; i++) {
        color += letters[Math.floor(Math.random() * 16)];
    }
    return color;
}

// 函式名稱: setRandomColor
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function setRandomColor() {
    const marqueeTexts = document.querySelectorAll(".marquee-text");
    marqueeTexts.forEach((text) => {
        text.style.color = getRandomColor();
    });
}

// 函式名稱: setRandomOrder
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function setRandomOrder() {
    const marqueeTexts = document.querySelectorAll(".marquee-text");
    marqueeTexts.forEach((text) => {
        const randomDelay = Math.random() * 5;
        text.style.animationDelay = `${randomDelay}s`;
    });
}

// 函式名稱: generateMarqueeText
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: count (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function generateMarqueeText(count) {
    const container = document.querySelector(".marquee-container");
    if (!container) return;

    for (let i = 0; i < count; i++) {
        const marqueeText = document.createElement("div");
        marqueeText.classList.add("marquee-text");
        marqueeText.textContent = "Ciallo～(∠・ω< )⌒☆";
        marqueeText.style.color = getRandomColor();
        marqueeText.style.animationDelay = `${Math.random() * 20}s`;
        container.appendChild(marqueeText);
    }
}

// 函式名稱: escapeHTML
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: str (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function escapeHTML(str) {
    const element = document.createElement("div");
    if (str) {
        element.innerText = str;
        element.textContent = str;
    }
    return element.innerHTML;
}

// 函式名稱: getURLParam
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: key (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function getURLParam(key) {
    return new URLSearchParams(window.location.search).get(key);
}

function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(";").shift();
}

// 函式名稱: htmlUnescape
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: str (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function htmlUnescape(str) {
    const div = document.createElement("div");
    div.innerHTML = str;
    return div.textContent;
}

// 函式名稱: normalizeLogs
// 作用: 正規化登入紀錄。
// 參數: payload (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function normalizeLogs(payload) {
    if (Array.isArray(payload)) return payload;
    if (Array.isArray(payload?.logs)) return payload.logs;
    return [];
}

// 函式名稱: showLoginHistory
// 作用: 渲染並顯示使用者登入歷史紀錄。
// 參數: username (any) - 函式輸入參數
// 回傳: Promise<any> - 函式處理後的回傳資料

async function showLoginHistory(username) {
    const loginHistorySection = document.getElementById("loginHistorySection");
    const loginHistoryTitle = document.getElementById("loginHistoryTitle");
    const loginHistory = document.getElementById("loginHistory");

    const response = await sendRequest(
        `${window.API.webauthn}/authentication/user-log`,
        "POST",
        { username }
    );

    if (loginHistoryTitle) {
        loginHistoryTitle.innerText = `${username} 的登入紀錄`;
    }

    if (!loginHistory) return;
    loginHistory.innerHTML = "";

    if (response?.error) {
        loginHistory.innerHTML =
            `<tr><td colspan="7" class="text-center text-danger">讀取登入紀錄失敗：${response.error}</td></tr>`;
        if (loginHistorySection) {
            loginHistorySection.classList.remove("d-none");
        }
        return;
    }

    const logs = normalizeLogs(response);
    if (!logs.length) {
        loginHistory.innerHTML =
            '<tr><td colspan="7" class="text-center text-warning">無登入紀錄</td></tr>';
    } else {
        logs.forEach((log) => {
            const loginStatus = log.login_status ?? log.loginStatus ?? 0;
            const loginTime = log.login_time ?? log.loginTime ?? "N/A";
            const row = `
                <tr>
                    <td>${loginStatus ? "✅" : "❌"}</td>
                    <td>${log.ip || "N/A"}</td>
                    <td>${log.os || "N/A"}</td>
                    <td>${log.device || "N/A"}</td>
                    <td>${log.browser || "N/A"}</td>
                    <td>${log.authenticator || "N/A"}</td>
                    <td>${loginTime || "N/A"}</td>
                </tr>
            `;
            loginHistory.innerHTML += row;
        });
    }

    if (loginHistorySection) {
        loginHistorySection.classList.remove("d-none");
    }
}

export {
    sendRequest,
    base64UrlToUint8Array,
    uint8ArrayToBase64Url,
    arrayBufferToBase64,
    arrayBufferToBase64Url,
    showMessage,
    appendMessage,
    NetworkError,
    hashPassword,
    credentialToJSON,
    getRandomColor,
    setRandomColor,
    setRandomOrder,
    generateMarqueeText,
    escapeHTML,
    convertCredential,
    getURLParam,
    getCookie,
    htmlUnescape,
    showLoginHistory,
};
