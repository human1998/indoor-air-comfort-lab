(function initializeHomeLab(global) {
    'use strict';

    const SCHEMA_VERSION = 3;
    const OUTDOOR_ID = 'outdoor';
    const AIR_DENSITY = 1.2;
    const PRESSURE_LIMIT = 100;
    const ROOM_TEMPLATES = Object.freeze({
        living: { name: '客厅', lengthM: 6.0, widthM: 4.0, heightM: 2.9 },
        master: { name: '主卧', lengthM: 4.0, widthM: 3.5, heightM: 2.9 },
        study: { name: '次卧 / 书房', lengthM: 3.5, widthM: 3.0, heightM: 2.9 },
        kitchen: { name: '厨房', lengthM: 3.2, widthM: 2.5, heightM: 2.8 },
        bathroom: { name: '卫生间', lengthM: 2.5, widthM: 1.8, heightM: 2.8 },
        corridor: { name: '走廊', lengthM: 4.0, widthM: 1.5, heightM: 2.9 },
        custom: { name: '自定义房间', lengthM: 3.5, widthM: 3.0, heightM: 2.9 }
    });

    let home = null;
    let activeRoomId = null;
    let viewMode = 'detail';
    let overviewHitRects = [];
    let lastNetworkDiagnostics = null;
    let initialized = false;

    function clone(value) {
        if (typeof structuredClone === 'function') return structuredClone(value);
        return JSON.parse(JSON.stringify(value));
    }

    function finite(value, fallback = 0) {
        const number = Number(value);
        return Number.isFinite(number) ? number : fallback;
    }

    function clampValue(value, min, max) {
        return Math.max(min, Math.min(max, finite(value, min)));
    }

    function createId(prefix) {
        return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;
    }

    function activeRoom() {
        return home?.rooms.find(room => room.id === activeRoomId) || null;
    }

    function roomVolume(room) {
        const geometry = room.geometry;
        return Math.max(1, geometry.lengthM * geometry.widthM * geometry.heightM);
    }

    function stateToRoom(name, templateId, geometry, legacyState, layout = { x: 0, y: 0 }) {
        const state = clone(legacyState);
        state.roomArea = geometry.lengthM * geometry.widthM;
        state.roomHeight = geometry.heightM;
        return {
            id: createId('room'),
            name,
            templateId,
            geometry: { ...geometry },
            layout: { ...layout },
            legacyState: state
        };
    }

    function createDefaultHome(legacyState, roomName = '默认房间') {
        const aspect = 1.5;
        const area = Math.max(4, finite(legacyState.roomArea, 15));
        const widthM = Math.sqrt(area / aspect);
        const lengthM = area / widthM;
        const room = stateToRoom(roomName, 'legacy_default', {
            lengthM,
            widthM,
            heightM: finite(legacyState.roomHeight, 2.9)
        }, legacyState);
        return {
            id: createId('home'),
            name: '我的家',
            outdoorZoneId: OUTDOOR_ID,
            rooms: [room],
            connections: [],
            createdAt: Date.now(),
            updatedAt: Date.now()
        };
    }

    function captureActiveRoom() {
        const room = activeRoom();
        if (!room || typeof collectFullState !== 'function') return;
        room.legacyState = clone(collectFullState());
        room.geometry.lengthM = finite(room.geometry.lengthM, 3.5);
        const capturedArea = Math.max(2.25, finite(room.legacyState.roomArea, room.geometry.lengthM * room.geometry.widthM));
        room.geometry.widthM = capturedArea / room.geometry.lengthM;
        room.geometry.heightM = finite(room.legacyState.roomHeight, room.geometry.heightM);
        room.legacyState.roomArea = room.geometry.lengthM * room.geometry.widthM;
        room.legacyState.roomHeight = room.geometry.heightM;
        synchronizeConnectionOpenings(room);
        home.updatedAt = Date.now();
    }

    function synchronizeConnectionOpenings(room) {
        (room.legacyState.components || []).forEach(component => {
            if (!component.connectionId) return;
            const connection = home.connections.find(item => item.id === component.connectionId);
            if (!connection) return;
            connection.openFraction = clampValue(finite(component.openAngle, 0) / 90, 0, 1);
            connection.geometry.widthM = Math.max(0.2, finite(component.width, 90) / 100);
            connection.geometry.heightM = Math.max(0.2, finite(component.height, 200) / 100);
            home.rooms.forEach(otherRoom => {
                if (otherRoom.id === room.id) return;
                (otherRoom.legacyState.components || []).forEach(mirror => {
                    if (mirror.connectionId !== connection.id) return;
                    mirror.openAngle = connection.openFraction * 90;
                    mirror.width = connection.geometry.widthM * 100;
                    mirror.height = connection.geometry.heightM * 100;
                });
            });
        });
    }

    function applyRoom(room) {
        if (!room || typeof applyFullState !== 'function') return;
        const nextState = clone(room.legacyState);
        nextState.roomArea = room.geometry.lengthM * room.geometry.widthM;
        nextState.roomHeight = room.geometry.heightM;
        applyFullState(nextState);
        activeRoomId = room.id;
        viewMode = 'detail';
        updateUI();
        global.requestAnimationFrame(() => updateCanvasDimensions());
    }

    function initialize() {
        if (initialized) return;
        home = createDefaultHome(collectFullState());
        activeRoomId = home.rooms[0].id;
        initialized = true;
        updateUI();
        reportAction('home_initialized');
    }

    function loadLegacyState(state, options = {}) {
        if (!state) return;
        if (!initialized) initialize();
        if (options.preserveHome) {
            applyFullState(clone(state));
            captureActiveRoom();
        } else {
            applyFullState(clone(state));
            home = createDefaultHome(clone(state), options.roomName || '默认房间');
            activeRoomId = home.rooms[0].id;
            viewMode = 'detail';
        }
        updateUI();
    }

    function loadSerialized(payload) {
        if (!payload?.home?.rooms?.length) return false;
        home = clone(payload.home);
        home.rooms.forEach(room => {
            room.geometry = room.geometry || { lengthM: 3.5, widthM: 3, heightM: 2.9 };
            room.layout = room.layout || { x: 0, y: 0 };
            room.legacyState = room.legacyState || {};
            room.legacyState.components = room.legacyState.components || [];
        });
        home.connections = home.connections || [];
        activeRoomId = home.rooms.some(room => room.id === payload.ui?.selectedRoomId)
            ? payload.ui.selectedRoomId
            : home.rooms[0].id;
        viewMode = payload.ui?.view === 'overview' ? 'overview' : 'detail';
        initialized = true;
        applyRoom(activeRoom());
        if (payload.ui?.view === 'overview') showOverview();
        reportAction('home_loaded');
        return true;
    }

    function serializeForSave() {
        captureActiveRoom();
        return {
            schemaVersion: SCHEMA_VERSION,
            home: clone(home),
            ui: { view: viewMode, selectedRoomId: activeRoomId }
        };
    }

    function switchRoom(roomId) {
        const room = home?.rooms.find(item => item.id === roomId);
        if (!room) return;
        captureActiveRoom();
        applyRoom(room);
        reportAction('room_opened');
    }

    function showOverview() {
        if (!initialized) initialize();
        captureActiveRoom();
        viewMode = 'overview';
        selectComponent(null);
        updateUI();
        global.requestAnimationFrame(() => updateCanvasDimensions());
        reportAction('home_overview_opened');
    }

    function isOverview() {
        return viewMode === 'overview';
    }

    function toggleAddRoomForm() {
        document.getElementById('homeAddRoomForm')?.classList.toggle('hidden');
    }

    function applyTemplateToForm(templateId) {
        const template = ROOM_TEMPLATES[templateId] || ROOM_TEMPLATES.custom;
        const values = {
            homeRoomName: template.name,
            homeRoomLength: template.lengthM,
            homeRoomWidth: template.widthM,
            homeRoomHeight: template.heightM
        };
        Object.entries(values).forEach(([id, value]) => { const element = document.getElementById(id); if (element) element.value = value; });
    }

    function buildNewRoomState(templateId, geometry, connectionId) {
        const source = clone(activeRoom()?.legacyState || collectFullState());
        source.roomArea = geometry.lengthM * geometry.widthM;
        source.roomHeight = geometry.heightM;
        source.indoorPressure = 0;
        source.indoorTemp = 24.5;
        source.indoorHumidity = 55;
        source.indoorHumidityRatio = NaN;
        source.indoorCO2 = 450;
        source.indoorTVOC = 300;
        source.indoorPM1_0 = 12;
        source.indoorPM2_5 = 25;
        source.indoorPM10 = 28;
        source.acOn = false;
        source.components = [
            { id: createId('window'), type: 'window', side: 'top', posRatio: 0.5, width: 120, height: 140, openAngle: 0, outdoorCoupled: true },
            { id: createId('door'), type: 'door', side: 'left', posRatio: 0.5, width: 90, height: 200, openAngle: 90, outdoorCoupled: false, connectionId },
            { id: createId('human'), type: 'human', x: 260, y: 220 }
        ];
        if (['living', 'study', 'master'].includes(templateId)) {
            source.components.push({ id: createId('freshair'), type: 'freshair', side: 'right', posRatio: 0.4, capacity: 0 });
        }
        return source;
    }

    function createRoomFromForm(connectionType) {
        if (!initialized) initialize();
        const templateId = document.getElementById('homeRoomTemplate')?.value || 'custom';
        const name = (document.getElementById('homeRoomName')?.value || '').trim();
        const geometry = {
            lengthM: finite(document.getElementById('homeRoomLength')?.value, NaN),
            widthM: finite(document.getElementById('homeRoomWidth')?.value, NaN),
            heightM: finite(document.getElementById('homeRoomHeight')?.value, NaN)
        };
        const parentId = document.getElementById('homeConnectRoom')?.value || activeRoomId;
        const errorElement = document.getElementById('homeAddRoomError');
        const invalid = !name || !Number.isFinite(geometry.lengthM) || !Number.isFinite(geometry.widthM) || !Number.isFinite(geometry.heightM)
            || geometry.lengthM < 1.5 || geometry.lengthM > 20 || geometry.widthM < 1.5 || geometry.widthM > 20 || geometry.heightM < 2.2 || geometry.heightM > 5;
        if (invalid) {
            if (errorElement) { errorElement.textContent = '请输入有效名称；长宽 1.5–20m，高度 2.2–5m。'; errorElement.classList.remove('hidden'); }
            return;
        }
        if (home.rooms.length >= 6) {
            if (errorElement) { errorElement.textContent = '当前版本最多支持 6 个房间。'; errorElement.classList.remove('hidden'); }
            return;
        }
        if (errorElement) errorElement.classList.add('hidden');
        captureActiveRoom();
        const parent = home.rooms.find(room => room.id === parentId) || activeRoom();
        const connectionId = createId('connection');
        const siblingIndex = home.rooms.filter(room => Math.abs(room.layout.x - parent.layout.x) < 0.2).length;
        const layout = {
            x: parent.layout.x + parent.geometry.lengthM + 0.5,
            y: parent.layout.y + Math.max(0, siblingIndex - 1) * (geometry.widthM + 0.5)
        };
        const state = buildNewRoomState(templateId, geometry, connectionId);
        const room = stateToRoom(name, templateId, geometry, state, layout);
        const openFraction = connectionType === 'open_passage' ? 1 : 1;
        const widthM = connectionType === 'open_passage' ? Math.min(2.4, Math.max(1.2, geometry.widthM * 0.65)) : 0.9;
        const connection = {
            id: connectionId,
            type: connectionType === 'open_passage' ? 'open_passage' : 'door',
            fromRoomId: parent.id,
            toRoomId: room.id,
            geometry: { widthM, heightM: connectionType === 'open_passage' ? Math.min(2.4, geometry.heightM) : 2.0, sillM: 0 },
            openFraction,
            dischargeCoefficient: connectionType === 'open_passage' ? 0.78 : 0.62,
            leakageAreaM2: 0.003
        };
        const parentDoor = {
            id: createId('door'), type: 'door', side: 'right', posRatio: 0.5,
            width: widthM * 100, height: connection.geometry.heightM * 100,
            openAngle: 90, outdoorCoupled: false, connectionId
        };
        parent.legacyState.components = parent.legacyState.components || [];
        parent.legacyState.components.push(parentDoor);
        room.legacyState.components.find(component => component.connectionId === connectionId).width = widthM * 100;
        home.rooms.push(room);
        home.connections.push(connection);
        home.updatedAt = Date.now();
        document.getElementById('homeAddRoomForm')?.classList.add('hidden');
        updateUI();
        showOverview();
        reportAction('room_created');
    }

    function deleteRoom(roomId) {
        if (!home || home.rooms.length <= 1) return;
        const room = home.rooms.find(item => item.id === roomId);
        if (!room || !global.confirm(`确认删除“${room.name}”及其连接？此操作会影响当前户型。`)) return;
        if (activeRoomId === roomId) captureActiveRoom();
        const removedConnectionIds = new Set(home.connections.filter(connection => connection.fromRoomId === roomId || connection.toRoomId === roomId).map(connection => connection.id));
        home.connections = home.connections.filter(connection => !removedConnectionIds.has(connection.id));
        home.rooms = home.rooms.filter(item => item.id !== roomId);
        home.rooms.forEach(item => {
            item.legacyState.components = (item.legacyState.components || []).filter(component => !removedConnectionIds.has(component.connectionId));
        });
        if (activeRoomId === roomId) activeRoomId = home.rooms[0].id;
        applyRoom(activeRoom());
        showOverview();
        reportAction('room_deleted');
    }

    function updateUI() {
        if (!home) return;
        const title = document.getElementById('homeContextTitle');
        const meta = document.getElementById('homeContextMeta');
        const room = activeRoom();
        if (title) title.textContent = viewMode === 'overview' ? home.name : room?.name || '房间';
        if (meta) meta.textContent = viewMode === 'overview'
            ? `${home.rooms.length} 个房间 · 点击房间进入设置`
            : `${room?.geometry.lengthM.toFixed(1)} × ${room?.geometry.widthM.toFixed(1)}m · 返回可查看全屋`;
        const count = document.getElementById('homeRoomCount');
        if (count) count.textContent = `${home.rooms.length} 个房间`;
        renderRoomList();
        refreshConnectionSelect();
    }

    function renderRoomList() {
        const list = document.getElementById('homeRoomList');
        if (!list) return;
        list.innerHTML = '';
        home.rooms.forEach(room => {
            const wrapper = document.createElement('span');
            wrapper.className = 'inline-flex items-center rounded border border-slate-700 bg-slate-900 overflow-hidden';
            const open = document.createElement('button');
            open.type = 'button';
            open.textContent = room.name;
            open.className = `min-h-11 px-2 text-[10px] ${room.id === activeRoomId ? 'text-cyan-300 bg-cyan-500/10' : 'text-slate-300'}`;
            open.onclick = () => switchRoom(room.id);
            wrapper.appendChild(open);
            if (home.rooms.length > 1) {
                const remove = document.createElement('button');
                remove.type = 'button';
                remove.textContent = '×';
                remove.className = 'min-h-11 min-w-11 border-l border-slate-700 text-rose-400';
                remove.setAttribute('aria-label', `删除${room.name}`);
                remove.onclick = () => deleteRoom(room.id);
                wrapper.appendChild(remove);
            }
            list.appendChild(wrapper);
        });
    }

    function refreshConnectionSelect() {
        const select = document.getElementById('homeConnectRoom');
        if (!select) return;
        const selected = select.value || activeRoomId;
        select.innerHTML = '';
        home.rooms.forEach(room => {
            const option = document.createElement('option');
            option.value = room.id;
            option.textContent = room.name;
            select.appendChild(option);
        });
        select.value = home.rooms.some(room => room.id === selected) ? selected : activeRoomId;
    }

    function openingArea(component) {
        const angle = clampValue(component.openAngle, 0, 90) * Math.PI / 180;
        return Math.max(0, finite(component.width, 0) / 100 * finite(component.height, 0) / 100 * Math.sin(angle));
    }

    function collectNetworkEdges(outdoor) {
        const edges = home.connections.map(connection => ({
            id: connection.id,
            kind: 'interior',
            a: connection.fromRoomId,
            b: connection.toRoomId,
            area: connection.leakageAreaM2 + connection.geometry.widthM * connection.geometry.heightM * connection.openFraction,
            openArea: connection.geometry.widthM * connection.geometry.heightM * connection.openFraction,
            cd: connection.dischargeCoefficient || 0.62,
            externalPressure: 0,
            connection
        }));
        home.rooms.forEach(room => {
            (room.legacyState.components || []).forEach(component => {
                if ((component.type !== 'window' && component.type !== 'door') || !component.outdoorCoupled) return;
                edges.push({
                    id: component.id,
                    kind: 'outdoor_opening',
                    a: room.id,
                    b: OUTDOOR_ID,
                    area: openingArea(component) + 0.0005,
                    openArea: openingArea(component),
                    cd: 0.62,
                    externalPressure: finite(component.exteriorPressurePa, 0),
                    component
                });
            });
            edges.push({
                id: `leak_${room.id}`,
                kind: 'envelope_leakage',
                a: room.id,
                b: OUTDOOR_ID,
                area: 0.003,
                openArea: 0,
                cd: 0.60,
                externalPressure: 0
            });
        });
        return edges;
    }

    function mechanicalFlow(room) {
        return (room.legacyState.components || []).reduce((sum, component) => {
            if (component.type === 'freshair') return sum + Math.max(0, finite(component.capacity, 0)) / 3600;
            return sum;
        }, 0);
    }

    function edgeFlow(edge, pressures) {
        const pa = edge.a === OUTDOOR_ID ? edge.externalPressure : pressures[edge.a];
        const pb = edge.b === OUTDOOR_ID ? edge.externalPressure : pressures[edge.b];
        const dp = finite(pa, 0) - finite(pb, 0);
        if (edge.area <= 0 || Math.abs(dp) < 1e-10) return 0;
        const velocity = Math.min(12, edge.cd * Math.sqrt(2 * Math.abs(dp) / AIR_DENSITY));
        return Math.sign(dp) * edge.area * velocity;
    }

    function networkResidual(pressures, edges) {
        const residual = {};
        home.rooms.forEach(room => { residual[room.id] = mechanicalFlow(room); });
        edges.forEach(edge => {
            const flow = edgeFlow(edge, pressures);
            if (edge.a !== OUTDOOR_ID) residual[edge.a] -= flow;
            if (edge.b !== OUTDOOR_ID) residual[edge.b] += flow;
        });
        return residual;
    }

    function solveLinearSystem(matrix, vector) {
        const size = vector.length;
        const augmented = matrix.map((row, index) => row.slice().concat(vector[index]));
        for (let column = 0; column < size; column++) {
            let pivot = column;
            for (let row = column + 1; row < size; row++) if (Math.abs(augmented[row][column]) > Math.abs(augmented[pivot][column])) pivot = row;
            if (Math.abs(augmented[pivot][column]) < 1e-12) return null;
            [augmented[column], augmented[pivot]] = [augmented[pivot], augmented[column]];
            const divisor = augmented[column][column];
            for (let item = column; item <= size; item++) augmented[column][item] /= divisor;
            for (let row = 0; row < size; row++) {
                if (row === column) continue;
                const factor = augmented[row][column];
                for (let item = column; item <= size; item++) augmented[row][item] -= factor * augmented[column][item];
            }
        }
        return augmented.map(row => row[size]);
    }

    function solvePressureNetwork(edges) {
        const ids = home.rooms.map(room => room.id);
        const pressures = {};
        home.rooms.forEach(room => { pressures[room.id] = clampValue(room.legacyState.indoorPressure, -PRESSURE_LIMIT, PRESSURE_LIMIT); });
        let converged = false;
        let maxResidual = Infinity;
        for (let iteration = 0; iteration < 48; iteration++) {
            const residualObject = networkResidual(pressures, edges);
            const residual = ids.map(id => residualObject[id]);
            maxResidual = Math.max(...residual.map(Math.abs));
            if (maxResidual < 0.1 / 3600) { converged = true; break; }
            const jacobian = ids.map(() => ids.map(() => 0));
            ids.forEach((id, column) => {
                // Large interior openings reach balance at very small pressure
                // differences. A small central difference keeps the Jacobian
                // sensitive in that near-zero range instead of oscillating.
                const epsilon = Math.max(1e-7, Math.abs(pressures[id]) * 1e-4);
                const raised = networkResidual({ ...pressures, [id]: pressures[id] + epsilon }, edges);
                const lowered = networkResidual({ ...pressures, [id]: pressures[id] - epsilon }, edges);
                ids.forEach((rowId, row) => { jacobian[row][column] = (raised[rowId] - lowered[rowId]) / (2 * epsilon); });
            });
            const delta = solveLinearSystem(jacobian, residual.map(value => -value));
            if (!delta) break;
            ids.forEach((id, index) => { pressures[id] = clampValue(pressures[id] + delta[index] * 0.8, -PRESSURE_LIMIT, PRESSURE_LIMIT); });
        }
        return { pressures, converged, maxResidualM3h: maxResidual * 3600 };
    }

    const TRANSPORT_FIELDS = [
        ['indoorTemp', 24.5],
        ['indoorHumidityRatio', NaN],
        ['indoorCO2', 450],
        ['indoorTVOC', 300],
        ['indoorPM1_0', 12],
        ['indoorPM2_5', 25],
        ['indoorPM10', 28]
    ];

    function outdoorField(outdoor, field, fallback) {
        const map = {
            indoorTemp: outdoor.temp,
            indoorHumidityRatio: humidityRatioFromRH(outdoor.temp, outdoor.humidity, outdoor.pressureHpa || 1013.25),
            indoorCO2: C.CO2_OUTDOOR,
            indoorTVOC: C.TVOC_OUTDOOR_REF,
            indoorPM1_0: outdoor.pm1_0,
            indoorPM2_5: outdoor.pm25,
            indoorPM10: outdoor.pm10
        };
        return finite(map[field], fallback);
    }

    function applyBackgroundSources(room, dt, outdoor) {
        if (room.id === activeRoomId) return;
        const state = room.legacyState;
        const volume = roomVolume(room);
        const components = state.components || [];
        const people = components.some(component => component.type === 'human') ? Math.max(1, finite(state.numOccupants, 1)) : 0;
        const freshAir = components.filter(component => component.type === 'freshair').reduce((sum, component) => sum + Math.max(0, finite(component.capacity, 0)), 0) / 3600;
        const infiltration = C.NATURAL_ACH * volume / 3600;
        const outdoorRate = (freshAir + infiltration) / volume;
        const outdoorAlpha = 1 - Math.exp(-outdoorRate * dt);
        TRANSPORT_FIELDS.forEach(([field, fallback]) => {
            let value = finite(state[field], field === 'indoorHumidityRatio' ? humidityRatioFromRH(finite(state.indoorTemp, 24.5), finite(state.indoorHumidity, 55)) : fallback);
            const target = outdoorField(outdoor, field, fallback);
            value += (target - value) * outdoorAlpha;
            state[field] = value;
        });
        state.indoorCO2 = clampValue(state.indoorCO2 + people * ((0.018 * finite(state.metabolicRate, 1)) / 3600) / volume * 1e6 * dt, C.CO2_MIN, C.CO2_MAX);
        state.indoorTVOC = clampValue(state.indoorTVOC + people * C.TVOC_EMISSION_HUMAN / 3600 / volume * dt - C.TVOC_DEGRADATION * state.indoorTVOC * dt, C.TVOC_MIN, C.TVOC_MAX);
        if (state.acOn) {
            const target = finite(state.acTargetTemp, 24);
            state.indoorTemp += (target - state.indoorTemp) * (1 - Math.exp(-dt / 600));
        }
        const purifierCadr = components.filter(component => component.type === 'purifier').reduce((sum, component) => sum + Math.max(0, finite(component.cadr, 0)), 0) / 3600;
        const purifierDecay = Math.exp(-purifierCadr / volume * dt);
        state.indoorPM1_0 *= purifierDecay;
        state.indoorPM2_5 *= purifierDecay;
        state.indoorPM10 *= purifierDecay;
        state.indoorHumidity = relativeHumidityFromRatio(state.indoorTemp, state.indoorHumidityRatio, outdoor.pressureHpa || 1013.25);
    }

    function transportNetwork(edges, pressures, dt, outdoor) {
        const deltas = new Map();
        home.rooms.forEach(room => {
            const fieldDelta = {};
            TRANSPORT_FIELDS.forEach(([field]) => { fieldDelta[field] = 0; });
            deltas.set(room.id, fieldDelta);
        });
        const diagnostics = [];
        edges.forEach(edge => {
            const flow = edgeFlow(edge, pressures);
            const roomA = home.rooms.find(room => room.id === edge.a);
            const roomB = home.rooms.find(room => room.id === edge.b);
            const mixing = edge.kind === 'interior' ? edge.openArea * 0.025 : 0;
            // The foreground room has already run the detailed legacy outdoor model.
            // Keep exterior edges in the pressure solve, but avoid applying that
            // outdoor transport a second time here.
            if (edge.kind !== 'interior' && roomA?.id === activeRoomId) return;
            TRANSPORT_FIELDS.forEach(([field, fallback]) => {
                const valueA = roomA ? finite(roomA.legacyState[field], fallback) : outdoorField(outdoor, field, fallback);
                const valueB = roomB ? finite(roomB.legacyState[field], fallback) : outdoorField(outdoor, field, fallback);
                if (roomA) {
                    const volumeA = roomVolume(roomA);
                    const advective = flow >= 0 ? -flow * valueA : -flow * valueB;
                    deltas.get(roomA.id)[field] += (advective + mixing * (valueB - valueA)) / volumeA;
                }
                if (roomB) {
                    const volumeB = roomVolume(roomB);
                    const advective = flow >= 0 ? flow * valueA : flow * valueB;
                    deltas.get(roomB.id)[field] += (advective + mixing * (valueA - valueB)) / volumeB;
                }
            });
            if (edge.kind === 'interior') diagnostics.push({
                connectionId: edge.id,
                fromRoomId: edge.a,
                toRoomId: edge.b,
                flowM3h: flow * 3600,
                exchangeM3h: mixing * 3600
            });
        });
        home.rooms.forEach(room => {
            const state = room.legacyState;
            const fieldDelta = deltas.get(room.id);
            TRANSPORT_FIELDS.forEach(([field, fallback]) => {
                const base = finite(state[field], fallback);
                state[field] = base + fieldDelta[field] * dt;
            });
            state.indoorCO2 = clampValue(state.indoorCO2, C.CO2_MIN, C.CO2_MAX);
            state.indoorTVOC = clampValue(state.indoorTVOC, C.TVOC_MIN, C.TVOC_MAX);
            state.indoorPM1_0 = Math.max(0, state.indoorPM1_0);
            state.indoorPM2_5 = Math.max(0, state.indoorPM2_5);
            state.indoorPM10 = Math.max(0, state.indoorPM10);
            state.indoorTemp = clampValue(state.indoorTemp, -30, 60);
            state.indoorHumidity = relativeHumidityFromRatio(state.indoorTemp, state.indoorHumidityRatio, outdoor.pressureHpa || 1013.25);
        });
        return diagnostics;
    }

    function applyActiveScalars() {
        const state = activeRoom()?.legacyState;
        if (!state) return;
        indoorPressure = finite(state.indoorPressure, 0);
        indoorTemp = finite(state.indoorTemp, 24.5);
        indoorHumidityRatio = finite(state.indoorHumidityRatio, humidityRatioFromRH(indoorTemp, finite(state.indoorHumidity, 55)));
        indoorHumidity = finite(state.indoorHumidity, relativeHumidityFromRatio(indoorTemp, indoorHumidityRatio));
        indoorCO2 = finite(state.indoorCO2, 450);
        indoorTVOC = finite(state.indoorTVOC, 300);
        indoorPM1_0 = finite(state.indoorPM1_0, 12);
        indoorPM2_5 = finite(state.indoorPM2_5, 25);
        indoorPM10 = finite(state.indoorPM10, 28);
    }

    function updateConnectionRuntime(diagnostics) {
        diagnostics.forEach(diagnostic => {
            home.rooms.forEach(room => {
                (room.legacyState.components || []).forEach(component => {
                    if (component.connectionId !== diagnostic.connectionId) return;
                    const outward = room.id === diagnostic.fromRoomId ? diagnostic.flowM3h : -diagnostic.flowM3h;
                    component.flowRate = Math.abs(outward) + diagnostic.exchangeM3h;
                    component.flowDirection = Math.abs(outward) >= 1 ? (outward > 0 ? 'out' : 'in') : 'exchange';
                    component.deltaPressurePa = (home.rooms.find(item => item.id === diagnostic.fromRoomId)?.legacyState.indoorPressure || 0)
                        - (home.rooms.find(item => item.id === diagnostic.toRoomId)?.legacyState.indoorPressure || 0);
                });
            });
        });
    }

    function step(dt, baseStepper) {
        if (!initialized) initialize();
        baseStepper(dt);
        captureActiveRoom();
        const outdoor = getOutdoorData();
        home.rooms.forEach(room => applyBackgroundSources(room, dt, outdoor));
        const edges = collectNetworkEdges(outdoor);
        const solved = solvePressureNetwork(edges);
        home.rooms.forEach(room => { room.legacyState.indoorPressure = solved.pressures[room.id]; });
        const connections = transportNetwork(edges, solved.pressures, dt, outdoor);
        updateConnectionRuntime(connections);
        applyActiveScalars();
        lastNetworkDiagnostics = {
            converged: solved.converged,
            maxResidualM3h: solved.maxResidualM3h,
            pressures: { ...solved.pressures },
            connections
        };
        if (lastEnvironmentDiagnostics) lastEnvironmentDiagnostics.homeNetwork = lastNetworkDiagnostics;
        if (viewMode === 'overview' && Math.floor(simHour * 10) % 10 === 0) updateUI();
    }

    function roomScore(room) {
        const state = room.legacyState;
        const tempPenalty = Math.min(35, Math.abs(finite(state.indoorTemp, 24) - 24) * 7);
        const co2Penalty = Math.max(0, finite(state.indoorCO2, 450) - 800) / 35;
        const pmPenalty = Math.max(0, finite(state.indoorPM2_5, 25) - 20) * 0.6;
        const humidityPenalty = Math.max(0, Math.abs(finite(state.indoorHumidity, 50) - 50) - 10) * 0.8;
        return Math.round(clampValue(100 - tempPenalty - co2Penalty - pmPenalty - humidityPenalty, 0, 100));
    }

    function roomColor(room) {
        const score = roomScore(room);
        if (score >= 80) return '#065f46';
        if (score >= 60) return '#854d0e';
        return '#7f1d1d';
    }

    function renderOverview(context, targetCanvas) {
        if (!home) return;
        const dpr = global.devicePixelRatio || 1;
        const width = targetCanvas.width / dpr;
        const height = targetCanvas.height / dpr;
        context.clearRect(0, 0, width, height);
        context.fillStyle = '#020617';
        context.fillRect(0, 0, width, height);
        const bounds = home.rooms.reduce((acc, room) => ({
            minX: Math.min(acc.minX, room.layout.x),
            minY: Math.min(acc.minY, room.layout.y),
            maxX: Math.max(acc.maxX, room.layout.x + room.geometry.lengthM),
            maxY: Math.max(acc.maxY, room.layout.y + room.geometry.widthM)
        }), { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity });
        const padding = 54;
        const scale = Math.max(20, Math.min((width - padding * 2) / Math.max(1, bounds.maxX - bounds.minX), (height - padding * 2) / Math.max(1, bounds.maxY - bounds.minY)));
        const contentWidth = (bounds.maxX - bounds.minX) * scale;
        const contentHeight = (bounds.maxY - bounds.minY) * scale;
        const originX = (width - contentWidth) / 2 - bounds.minX * scale;
        const originY = (height - contentHeight) / 2 - bounds.minY * scale;
        overviewHitRects = [];

        home.connections.forEach(connection => {
            const a = home.rooms.find(room => room.id === connection.fromRoomId);
            const b = home.rooms.find(room => room.id === connection.toRoomId);
            if (!a || !b) return;
            const ax = originX + (a.layout.x + a.geometry.lengthM / 2) * scale;
            const ay = originY + (a.layout.y + a.geometry.widthM / 2) * scale;
            const bx = originX + (b.layout.x + b.geometry.lengthM / 2) * scale;
            const by = originY + (b.layout.y + b.geometry.widthM / 2) * scale;
            const diagnostic = lastNetworkDiagnostics?.connections.find(item => item.connectionId === connection.id);
            const signed = finite(diagnostic?.flowM3h, 0);
            const fromX = signed >= 0 ? ax : bx;
            const fromY = signed >= 0 ? ay : by;
            const toX = signed >= 0 ? bx : ax;
            const toY = signed >= 0 ? by : ay;
            context.strokeStyle = connection.type === 'open_passage' ? '#a78bfa' : '#38bdf8';
            context.lineWidth = 3;
            context.beginPath(); context.moveTo(fromX, fromY); context.lineTo(toX, toY); context.stroke();
            const angle = Math.atan2(toY - fromY, toX - fromX);
            context.fillStyle = context.strokeStyle;
            context.beginPath();
            context.moveTo(toX, toY);
            context.lineTo(toX - 10 * Math.cos(angle - Math.PI / 6), toY - 10 * Math.sin(angle - Math.PI / 6));
            context.lineTo(toX - 10 * Math.cos(angle + Math.PI / 6), toY - 10 * Math.sin(angle + Math.PI / 6));
            context.closePath(); context.fill();
            context.font = '11px sans-serif';
            context.textAlign = 'center';
            context.fillText(`${Math.abs(signed).toFixed(0)} m³/h`, (ax + bx) / 2, (ay + by) / 2 - 7);
        });

        home.rooms.forEach(room => {
            const x = originX + room.layout.x * scale;
            const y = originY + room.layout.y * scale;
            const roomWidth = room.geometry.lengthM * scale;
            const roomHeightPx = room.geometry.widthM * scale;
            overviewHitRects.push({ roomId: room.id, x, y, width: roomWidth, height: roomHeightPx });
            context.fillStyle = roomColor(room);
            context.globalAlpha = 0.72;
            context.fillRect(x, y, roomWidth, roomHeightPx);
            context.globalAlpha = 1;
            context.strokeStyle = room.id === activeRoomId ? '#22d3ee' : '#94a3b8';
            context.lineWidth = room.id === activeRoomId ? 4 : 2;
            context.strokeRect(x, y, roomWidth, roomHeightPx);
            context.fillStyle = '#f8fafc';
            context.textAlign = 'center';
            context.font = 'bold 14px sans-serif';
            context.fillText(room.name, x + roomWidth / 2, y + roomHeightPx / 2 - 10);
            context.font = '12px ui-monospace, monospace';
            context.fillText(`${roomScore(room)}分 · ${finite(room.legacyState.indoorCO2, 450).toFixed(0)}ppm`, x + roomWidth / 2, y + roomHeightPx / 2 + 10);
            context.fillStyle = '#cbd5e1';
            context.font = '10px sans-serif';
            context.fillText(`${finite(room.legacyState.indoorTemp, 24).toFixed(1)}°C · PM2.5 ${finite(room.legacyState.indoorPM2_5, 25).toFixed(0)}`, x + roomWidth / 2, y + roomHeightPx / 2 + 28);
        });
        context.fillStyle = '#94a3b8';
        context.font = '12px sans-serif';
        context.textAlign = 'left';
        context.fillText('点击房间进入详细设置 · 箭头表示房间间净流向', 18, 24);
    }

    function handleOverviewPointer(event) {
        const rect = canvas.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;
        const hit = overviewHitRects.find(item => x >= item.x && x <= item.x + item.width && y >= item.y && y <= item.y + item.height);
        if (hit) switchRoom(hit.roomId);
    }

    function reportAction(eventId) {
        global.ToyBridge?.reportAction?.(eventId);
    }

    async function saveCloud() {
        const status = document.getElementById('homeCloudStatus');
        if (status) status.textContent = '正在同步当前户型…';
        const result = await global.ToyBridge?.saveCloudSnapshot?.(serializeForSave()) || { ok: false, reason: 'unsupported' };
        if (status) status.textContent = result.ok
            ? `已同步当前户型（${result.chunks} 个安全分块）`
            : '当前环境未登录或不支持云同步，本地存档不受影响。';
        if (result.ok) reportAction('home_cloud_saved');
        return result;
    }

    async function loadCloud() {
        const status = document.getElementById('homeCloudStatus');
        if (status) status.textContent = '正在读取云端户型…';
        const payload = await global.ToyBridge?.loadCloudSnapshot?.();
        const loaded = payload ? loadSerialized(payload) : false;
        if (status) status.textContent = loaded
            ? '云端户型已恢复。'
            : '没有可用的完整云端户型，本地状态未改变。';
        if (loaded) reportAction('home_cloud_loaded');
        return loaded;
    }

    global.HomeLab = Object.freeze({
        initialize,
        isOverview,
        showOverview,
        switchRoom,
        handleOverviewPointer,
        renderOverview,
        step,
        serializeForSave,
        loadSerialized,
        loadLegacyState,
        toggleAddRoomForm,
        applyTemplateToForm,
        createRoomFromForm,
        deleteRoom,
        reportAction,
        saveCloud,
        loadCloud,
        diagnostics: () => clone(lastNetworkDiagnostics),
        model: () => clone(home),
        templates: ROOM_TEMPLATES
    });
})(window);
