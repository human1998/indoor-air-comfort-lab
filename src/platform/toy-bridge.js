(function initializeToyBridge(global) {
    'use strict';

    const SDK_URL = '//s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js';
    const CLOUD_PREFIX = 'iaq_home_v3';
    const CHUNK_SIZE = 900;
    let sdkPromise = null;

    function shouldLoadSDK() {
        return /(^|\.)bilibili\.com$/i.test(global.location?.hostname || '')
            || new URLSearchParams(global.location?.search || '').get('toySdk') === '1';
    }

    function loadSDK() {
        if (global.toy) return Promise.resolve(global.toy);
        if (!shouldLoadSDK()) return Promise.resolve(null);
        if (sdkPromise) return sdkPromise;
        sdkPromise = new Promise(resolve => {
            const script = document.createElement('script');
            script.src = SDK_URL;
            script.async = true;
            script.onload = () => resolve(global.toy || null);
            script.onerror = () => resolve(null);
            document.head.appendChild(script);
        });
        return sdkPromise;
    }

    async function supported(ability) {
        const sdk = await loadSDK();
        if (!sdk || typeof sdk.isSupport !== 'function') return false;
        try { return Boolean(await sdk.isSupport(ability)); }
        catch (error) { console.warn('[ToyBridge:isSupport]', ability, error); return false; }
    }

    async function reportAction(userEventId) {
        if (!/^[a-z0-9_-]{1,64}$/i.test(userEventId || '')) return false;
        if (!await supported('reportAction')) return false;
        try {
            await global.toy.reportAction({ userEventId });
            return true;
        } catch (error) {
            console.warn('[ToyBridge:reportAction]', error);
            return false;
        }
    }

    async function getProfile() {
        if (!await supported('getUserProfile')) return null;
        try { return await global.toy.getUserProfile(); }
        catch (error) { console.warn('[ToyBridge:getProfile]', error); return null; }
    }

    async function navigateToVideo(bvid) {
        if (!/^BV[a-zA-Z0-9]+$/.test(bvid || '')) return false;
        if (!await supported('navigate')) return false;
        try {
            await global.toy.navigate({ type: 'video', id: bvid, extra: { from: 'indoor_air_comfort_lab' } });
            return true;
        } catch (error) {
            console.warn('[ToyBridge:navigate]', error);
            return false;
        }
    }

    function checksum(text) {
        let hash = 2166136261;
        for (let index = 0; index < text.length; index++) {
            hash ^= text.charCodeAt(index);
            hash = Math.imul(hash, 16777619);
        }
        return (hash >>> 0).toString(16).padStart(8, '0');
    }

    async function saveCloudSnapshot(snapshot) {
        if (!await supported('setCloudStorage')) return { ok: false, reason: 'unsupported' };
        let serialized;
        try { serialized = JSON.stringify(snapshot); }
        catch (error) { return { ok: false, reason: 'serialize_failed' }; }
        const chunks = [];
        for (let offset = 0; offset < serialized.length; offset += CHUNK_SIZE) chunks.push(serialized.slice(offset, offset + CHUNK_SIZE));
        if (chunks.length > 110) return { ok: false, reason: 'snapshot_too_large' };
        const version = Date.now().toString(36);
        const items = {};
        chunks.forEach((chunk, index) => { items[`${CLOUD_PREFIX}_chunk_${String(index).padStart(3, '0')}`] = chunk; });
        const manifest = JSON.stringify({ schemaVersion: 3, version, chunks: chunks.length, checksum: checksum(serialized), savedAt: Date.now() });
        try {
            await global.toy.setCloudStorage(items);
            await global.toy.setCloudStorage({ [`${CLOUD_PREFIX}_manifest`]: manifest });
            await global.toy.setCloudStorage({ [`${CLOUD_PREFIX}_commit`]: version });
            return { ok: true, chunks: chunks.length };
        } catch (error) {
            console.warn('[ToyBridge:saveCloudSnapshot]', error);
            return { ok: false, reason: 'write_failed' };
        }
    }

    async function loadCloudSnapshot() {
        if (!await supported('getCloudStorage')) return null;
        try {
            const head = await global.toy.getCloudStorage([`${CLOUD_PREFIX}_manifest`, `${CLOUD_PREFIX}_commit`]);
            const manifest = JSON.parse(head[`${CLOUD_PREFIX}_manifest`] || 'null');
            const commit = head[`${CLOUD_PREFIX}_commit`];
            if (!manifest || manifest.version !== commit || !Number.isInteger(manifest.chunks)) return null;
            const keys = Array.from({ length: manifest.chunks }, (_, index) => `${CLOUD_PREFIX}_chunk_${String(index).padStart(3, '0')}`);
            const values = await global.toy.getCloudStorage(keys);
            const serialized = keys.map(key => values[key] || '').join('');
            if (checksum(serialized) !== manifest.checksum) return null;
            return JSON.parse(serialized);
        } catch (error) {
            console.warn('[ToyBridge:loadCloudSnapshot]', error);
            return null;
        }
    }

    async function submitChallengeScore(score, board = 1) {
        const normalized = Math.round(Number(score));
        if (!Number.isFinite(normalized) || normalized < -16777216 || normalized > 16777215) return null;
        if (!await supported('submitScore')) return null;
        try { return await global.toy.submitScore({ board, score: normalized }); }
        catch (error) { console.warn('[ToyBridge:submitScore]', error); return null; }
    }

    global.ToyBridge = Object.freeze({
        loadSDK,
        supported,
        reportAction,
        getProfile,
        navigateToVideo,
        saveCloudSnapshot,
        loadCloudSnapshot,
        submitChallengeScore,
        isAvailable: () => Boolean(global.toy)
    });

    if (shouldLoadSDK()) loadSDK();
})(window);
