import {
    NetworkError,
    appendMessage,
    base64UrlToUint8Array,
    convertCredential,
    generateMarqueeText,
    hashPassword,
    sendRequest,
    setRandomColor,
    setRandomOrder,
    showLoginHistory,
    showMessage,
} from "./web_functions.js";

window.register = register;
window.verify_register = verify_register;
window.clearData = clearData;
window.toggleCollapse = toggleCollapse;
window.logout = logout;

document.addEventListener("DOMContentLoaded", async () => {
    initializeOAuthCompatibility();
    await updateUserList();
    await renderCurrentSession();

    const container = document.querySelector(".marquee-container");
    if (container && !container.dataset.initialized) {
        generateMarqueeText(80);
        setRandomColor();
        setRandomOrder();
        container.dataset.initialized = "true";
    }
});

const OAUTH_STATE_KEY = "oauth_state";
const OAUTH_POPUP_LINK_ID = "oauthEntryLink";

// 函式名稱: generateOAuthState
// 作用: 產生OAuth、狀態。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function generateOAuthState() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
        return window.crypto.randomUUID();
    }
    return `oauth-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

// 函式名稱: buildOAuthAuthorizeUrl
// 作用: 建立OAuth。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function buildOAuthAuthorizeUrl() {
    const source = window.location.origin;
    const dist = source;
    const state = generateOAuthState();
    sessionStorage.setItem(OAUTH_STATE_KEY, state);

    const params = new URLSearchParams({
        source,
        dist,
        redirect_uri: `${window.location.origin}/oauth/callback`,
        response_type: "JWT",
        scope: "openid",
        state,
    });
    return `${window.API.token}/oauth2/authorize?${params.toString()}`;
}

// 函式名稱: initializeOAuthEntryLink
// 作用: 初始化 OAuth 入口連結與查詢參數。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function initializeOAuthEntryLink() {
    const link = document.getElementById(OAUTH_POPUP_LINK_ID);
    if (!link) return;

    const refreshHref = () => {
        link.href = buildOAuthAuthorizeUrl();
    };

    refreshHref();
    link.addEventListener("click", refreshHref);
}

let oauthMessageListenerInitialized = false;

// 函式名稱: initializeOAuthMessageListener
// 作用: 監聽 OAuth popup 回傳訊息並驗證來源。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function initializeOAuthMessageListener() {
    if (oauthMessageListenerInitialized) return;
    oauthMessageListenerInitialized = true;

    window.addEventListener("message", async (event) => {
        if (event.origin !== window.location.origin) return;

        const payload = event.data;
        if (!payload || typeof payload !== "object") return;
        if (!("state" in payload) && !("status" in payload) && !("token" in payload)) {
            return;
        }

        const expectedState = sessionStorage.getItem(OAUTH_STATE_KEY);
        if (!expectedState || payload.state !== expectedState) {
            alert("OAuth 驗證失敗：state 不一致。");
            return;
        }
        sessionStorage.removeItem(OAUTH_STATE_KEY);

        if (payload.status !== "login_success") {
            const reason = payload.error || payload.status || "unknown_error";
            alert(`OAuth 登入失敗：${reason}`);
            return;
        }

        if (!payload.token) {
            alert("OAuth 登入失敗：未收到 token。");
            return;
        }

        try {
            const sessionResult = await sendRequest(
                `${window.API.token}/oauth2/session`,
                "POST",
                { access_token: payload.token }
            );
            if (sessionResult?.error) {
                alert(`OAuth 建立 session 失敗：${sessionResult.error}`);
                return;
            }

            await renderCurrentSession();
            await updateUserList();
            alert("OAuth 登入成功。");
        } catch (error) {
            console.error("OAuth 訊息處理失敗:", error);
            alert("OAuth 登入流程失敗，請查看主控台。");
        }
    });
}

// 函式名稱: initializeOAuthCompatibility
// 作用: 套用舊版 OAuth 參數相容邏輯。
// 參數: 無
// 回傳: any - 函式處理後的回傳資料

function initializeOAuthCompatibility() {
    initializeOAuthEntryLink();
    initializeOAuthMessageListener();
}

function getSignCount(payload) {
    return payload?.sign_count ?? payload?.signCount ?? 0;
}

// 函式名稱: normalizeUserList
// 作用: 呼叫 WebAuthn 註冊流程並送出憑證資料。
// 參數: response (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function normalizeUserList(response) {
    const users = Array.isArray(response)
        ? response
        : Array.isArray(response?.users)
          ? response.users
          : Array.isArray(response?.rows)
            ? response.rows
            : [];

    return users.map((user) => {
        if (Array.isArray(user)) {
            return {
                id: user[0],
                username: user[1],
                registeredAt: user[3],
            };
        }
        return {
            id: user.id,
            username: user.username,
            registeredAt: user.registeredAt,
        };
    }).filter((user) => user && user.username);
}

// 函式名稱: register
// 作用: 呼叫 WebAuthn 註冊流程並送出憑證資料。
// 參數: 無
// 回傳: Promise<any> - 函式處理後的回傳資料

async function register() {
    const username = document.getElementById("username").value.trim();
    if (!username) {
        alert("請輸入使用者名稱");
        return;
    }

    try {
        const options = await sendRequest(`${window.API.webauthn}/register/begin`, "POST", {
            username,
        });
        if (options.error) {
            alert(`註冊失敗：${options.error}`);
            return;
        }

        showMessage("Register_Challenge", options.publicKey.challenge);
        options.publicKey.challenge = base64UrlToUint8Array(options.publicKey.challenge);
        options.publicKey.user.id = base64UrlToUint8Array(options.publicKey.user.id);

        const credential = await navigator.credentials.create({ publicKey: options.publicKey });
        const payload = { username, credential: convertCredential(credential, navigator.userAgent) };

        showMessage(
            "Register_credentialInfo",
            `User: ${username}\n註冊驗證器後得到的 credential\n${JSON.stringify(payload.credential, null, 2)}`
        );

        const result = await sendRequest(`${window.API.webauthn}/register/finish`, "POST", payload);
        if (result.error) {
            alert(`註冊完成失敗：${result.error}`);
            return;
        }

        appendMessage("Register_credentialInfo", `\n簽名計數：${getSignCount(result)} 次`);
        alert("註冊成功，接下來可直接登入測試。");
        await updateUserList();
    } catch (error) {
        if (NetworkError(error)) {
            location.reload();
            return;
        }
        console.error("註冊流程失敗:", error);
        alert("註冊流程失敗，請查看主控台。");
    }
}

// 函式名稱: verify_register
// 作用: 呼叫 WebAuthn 登入流程並送出 assertion。
// 參數: 無
// 回傳: Promise<any> - 函式處理後的回傳資料

async function verify_register() {
    const username = document.getElementById("username").value.trim();
    if (!username) {
        alert("請輸入使用者名稱");
        return;
    }

    try {
        const options = await sendRequest(
            `${window.API.webauthn}/authentication/begin`,
            "POST",
            { username }
        );
        if (options.error) {
            alert(`認證失敗：${options.error}`);
            return;
        }

        showMessage("Verify_Challenge", options.publicKey.challenge);
        options.publicKey.challenge = base64UrlToUint8Array(options.publicKey.challenge);
        options.publicKey.allowCredentials = (options.publicKey.allowCredentials || []).map((cred) => ({
            id: base64UrlToUint8Array(cred.id),
            type: cred.type,
        }));

        const assertion = await navigator.credentials.get({ publicKey: options.publicKey });
        showMessage(
            "verify-register_credentialInfo",
            `User: ${username}\n瀏覽器驗證後的資料\n${JSON.stringify(assertion, null, 2)}`
        );

        const verifyPayload = {
            username,
            credential: convertCredential(assertion, navigator.userAgent),
        };
        const verifyResult = await sendRequest(
            `${window.API.webauthn}/authentication/finish`,
            "POST",
            verifyPayload
        );
        if (verifyResult.error) {
            alert(`登入驗證失敗：${verifyResult.error}`);
            return;
        }

        appendMessage(
            "verify-register_credentialInfo",
            `\n簽名計數：${getSignCount(verifyResult)} 次`
        );

        if (verifyResult.access_token) {
            await sendRequest(`${window.API.token}/oauth2/session`, "POST", {
                access_token: verifyResult.access_token,
            });
        }

        await showLoginHistory(username);
        await updateUserList();
        await renderCurrentSession();
        document.getElementById("username").value = "";
        alert("認證成功。");
    } catch (error) {
        if (NetworkError(error)) {
            location.reload();
            return;
        }
        console.error("認證流程失敗:", error);
        alert("認證流程失敗，請查看主控台。");
    }
}

// 函式名稱: logout
// 作用: 清除登入 cookie 並結束目前 session。
// 參數: 無
// 回傳: Promise<any> - 函式處理後的回傳資料

async function logout() {
    await sendRequest(`${window.API.token}/logout`, "POST");
    alert("已登出");
    await renderCurrentSession();
}

// 函式名稱: clearData
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: 無
// 回傳: Promise<any> - 函式處理後的回傳資料

async function clearData() {
    if (!confirm("確定要清除全部憑證資訊嗎？此操作無法復原。")) return;

    const password = prompt("請輸入密碼以確認清除操作：");
    if (!password) {
        alert("未輸入密碼，操作已取消。");
        return;
    }

    try {
        const hashedPassword = await hashPassword(password);
        const result = await sendRequest(`${window.API.identity}/clear`, "POST", hashedPassword);
        if (result.error || result.status === "error") {
            alert(`清除失敗：${result.error || "未知錯誤"}`);
            return;
        }

        showMessage("Register_credentialInfo", "");
        showMessage("verify-register_credentialInfo", "");
        document.getElementById("username").value = "";
        await updateUserList();
        await renderCurrentSession();
        alert("資料已清除。");
    } catch (error) {
        if (NetworkError(error)) {
            location.reload();
            return;
        }
        console.error("清除資料失敗:", error);
        alert("清除資料失敗。");
    }
}

// 函式名稱: renderCurrentSession
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: 無
// 回傳: Promise<any> - 函式處理後的回傳資料

async function renderCurrentSession() {
    const dashboard = document.getElementById("dashboard");
    const rows = document.querySelectorAll(".row");
    const welcomeUsername = document.getElementById("welcomeUsername");

    const me = await sendRequest(`${window.API.token}/oauth2/me`, "GET");
    if (me.error || !me.user) {
        dashboard.style.display = "none";
        rows.forEach((row) => {
            row.style.display = "flex";
        });
        return;
    }

    const user = me.user;
    dashboard.style.display = "block";
    rows.forEach((row) => {
        row.style.display = "none";
    });

    if (welcomeUsername) {
        welcomeUsername.innerText = ` ${user.sub || "Unknown"}`;
    }

    if (user.sub) {
        await showLoginHistory(user.sub);
    }
}

// 函式名稱: updateUserList
// 作用: 建立或更新前端 DOM 與互動事件。
// 參數: 無
// 回傳: Promise<any> - 函式處理後的回傳資料

async function updateUserList() {
    const userList = document.getElementById("userList");
    if (!userList) return;
    userList.innerHTML = "";

    try {
        const response = await sendRequest(`${window.API.identity}/users`, "GET");
        if (!response || response.error) {
            throw new Error(response?.error || "回應格式錯誤");
        }

        const users = normalizeUserList(response);
        if (!users.length) {
            userList.innerHTML =
                '<tr><td colspan="3" class="text-center text-warning">目前無使用者資料</td></tr>';
            return;
        }

        users.forEach((user) => {
            const row = document.createElement("tr");

            const tdId = document.createElement("td");
            tdId.textContent = user.id ?? "";
            row.appendChild(tdId);

            const tdUsername = document.createElement("td");
            tdUsername.textContent = user.username ?? "";
            row.appendChild(tdUsername);

            const tdRegisteredAt = document.createElement("td");
            tdRegisteredAt.textContent = user.registeredAt ?? "";
            row.appendChild(tdRegisteredAt);

            userList.appendChild(row);
        });
    } catch (error) {
        console.error("載入使用者清單失敗:", error);
        userList.innerHTML =
            '<tr><td colspan="3" class="text-center text-danger">無法載入使用者資料</td></tr>';
    }
}

// 函式名稱: toggleCollapse
// 作用: 切換區塊展開/收合顯示狀態。
// 參數: id (any) - 函式輸入參數
//      btn (any) - 函式輸入參數
// 回傳: any - 函式處理後的回傳資料

function toggleCollapse(id, btn) {
    const section = document.getElementById(id);
    if (!section) return;
    section.classList.toggle("show");
    btn.innerHTML = section.classList.contains("show") ? "▼" : "▶";
}

export {
    register,
    verify_register,
    clearData,
    logout,
    updateUserList,
};
