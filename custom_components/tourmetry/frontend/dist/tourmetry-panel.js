// node_modules/@lit/reactive-element/css-tag.js
var f = globalThis, p = f.ShadowRoot && (f.ShadyCSS === void 0 || f.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, m = Symbol(), b = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, n) {
		if (this._$cssResult$ = !0, n !== m) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, t = this.t;
		if (p && e === void 0) {
			let n = t !== void 0 && t.length === 1;
			n && (e = b.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), n && b.set(t, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, m), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, m), s = (e, t) => {
	if (p) e.adoptedStyleSheets = t.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let n of t) {
		let t = document.createElement("style"), r = f.litNonce;
		r !== void 0 && t.setAttribute("nonce", r), t.textContent = n.cssText, e.appendChild(t);
	}
}, c = p ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, 
// node_modules/@lit/reactive-element/reactive-element.js
{ is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: ee, getOwnPropertySymbols: te, getPrototypeOf: ne } = Object, e = globalThis, t = e.trustedTypes, re = t ? t.emptyScript : "", n = e.reactiveElementPolyfillSupport, h = (e, t) => e, g = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? re : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, _ = (e, t) => !l(e, t), v = {
	attribute: !0,
	type: String,
	converter: g,
	reflect: !1,
	useDefault: !1,
	hasChanged: _
};
Symbol.metadata ??= Symbol("metadata"), e.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var y = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = v) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? v;
	}
	static _$Ei() {
		if (this.hasOwnProperty(h("elementProperties"))) return;
		let e = ne(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(h("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(h("properties"))) {
			let e = this.properties, t = [...ee(e), ...te(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? g : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? g : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? _)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			(e = this.shouldUpdate(t)) ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
y.elementStyles = [], y.shadowRootOptions = { mode: "open" }, y[h("elementProperties")] = /* @__PURE__ */ new Map(), y[h("finalized")] = /* @__PURE__ */ new Map(), n?.({ ReactiveElement: y }), (e.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var r = globalThis, x = (e) => e, S = r.trustedTypes, C = S ? S.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, w = "$lit$", T = `lit$${Math.random().toFixed(9).slice(2)}$`, ie = "?" + T, ae = `<${ie}>`, E = document, D = () => E.createComment(""), O = (e) => e === null || typeof e != "object" && typeof e != "function", k = Array.isArray, A = "[ 	\n\f\r]", j = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, M = /-->/g, N = />/g, P = RegExp(`>|${A}(?:([^\\s"'>=/]+)(${A}*=${A}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), F = /'/g, I = /"/g, L = /^(?:script|style|textarea|title)$/i, R = (e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}), z = R(1), B = R(2), V = Symbol.for("lit-noChange"), H = Symbol.for("lit-nothing"), U = /* @__PURE__ */ new WeakMap(), W = E.createTreeWalker(E, 129);
function G(e, t) {
	if (!k(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return C === void 0 ? t : C.createHTML(t);
}
var oe = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = j;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, (c = o.exec(n)) !== null);) u = o.lastIndex, o === j ? c[1] === "!--" ? o = M : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = P) : (L.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = P) : o = N : o === P ? c[0] === ">" ? (o = i ?? j, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? P : c[3] === "\"" ? I : F) : o === I || o === F ? o = P : o === M || o === N ? o = j : (o = P, i = void 0);
		let d = o === P && e[t + 1].startsWith("/>") ? " " : "";
		a += o === j ? n + ae : l >= 0 ? (r.push(s), n.slice(0, l) + w + n.slice(l) + T + d) : n + T + (l === -2 ? t : d);
	}
	return [G(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, K = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = oe(t, n);
		if (this.el = e.createElement(l, r), W.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = W.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(w)) {
					let t = u[o++], n = i.getAttribute(e).split(T), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? ce : r[1] === "?" ? le : r[1] === "@" ? ue : Y
					}), i.removeAttribute(e);
				} else e.startsWith(T) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (L.test(i.tagName)) {
					let e = i.textContent.split(T), t = e.length - 1;
					if (t > 0) {
						i.textContent = S ? S.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], D()), W.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], D());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === ie) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(T, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += T.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = E.createElement("template");
		return n.innerHTML = e, n;
	}
};
function q(e, t, n = e, r) {
	if (t === V) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = O(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e))._$AT(e, n, r), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = q(e, i._$AS(e, t.values), i, r)), t;
}
var se = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? E).importNode(t, !0);
		W.currentNode = r;
		let i = W.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new J(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new de(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = W.nextNode(), a++);
		}
		return W.currentNode = E, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, J = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = H, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = q(this, e, t), O(e) ? e === H || e == null || e === "" ? (this._$AH !== H && this._$AR(), this._$AH = H) : e !== this._$AH && e !== V && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? ((e) => k(e) || typeof e?.[Symbol.iterator] == "function")(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== H && O(this._$AH) ? this._$AA.nextSibling.data = e : this.T(E.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = K.createElement(G(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new se(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = U.get(e.strings);
		return t === void 0 && U.set(e.strings, t = new K(e)), t;
	}
	k(t) {
		k(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(D()), this.O(D()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = x(e).nextSibling;
			x(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, Y = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = H, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = H;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = q(this, e, t, 0), (a = !O(e) || e !== this._$AH && e !== V) && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) (s = q(this, r[n + o], t, o)) === V && (s = this._$AH[o]), a ||= !O(s) || s !== this._$AH[o], s === H ? e = H : e !== H && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === H ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, ce = class extends Y {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === H ? void 0 : e;
	}
}, le = class extends Y {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== H);
	}
}, ue = class extends Y {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = q(this, e, t, 0) ?? H) === V) return;
		let n = this._$AH, r = e === H && n !== H || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== H && (n === H || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, de = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		q(this, e);
	}
};
(0, r.litHtmlPolyfillSupport)?.(K, J), (r.litHtmlVersions ??= []).push("3.3.3");
var et = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new J(t.insertBefore(D(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, 
// node_modules/lit-element/lit-element.js
X = globalThis, Z = class extends y {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = et(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return V;
	}
};
Z._$litElement$ = !0, Z.finalized = !0, X.litElementHydrateSupport?.({ LitElement: Z }), (0, X.litElementPolyfillSupport)?.({ LitElement: Z }), (X.litElementVersions ??= []).push("4.2.2");
// src/tourmetry-panel.ts
var tt = "https://github.com/tourmetry/ha-tourmetry", nt = "0.3.2", Q = 20, rt = 200, it = 240, at = {
	de: {
		menuLabel: "Menü öffnen",
		eyebrow: "Home Assistant Integration · Meilenstein 2.1",
		heroTitle: "Deine Fahrten. Klar auf der Karte.",
		heroLead: "TourMetry macht aus deinem Fahrtenverlauf in InfluxDB ein verständliches Fahrtenbuch: Strecke, Dauer, Distanz und Verbrauch – direkt in Home Assistant.",
		statusPill: "Fahrtenanalyse aktiv",
		statusPillError: "Datenvorschau nicht verfügbar",
		builtTitle: "Was schon steht",
		builtItems: [
			"Integration und Sidebar-Panel in Home Assistant",
			"InfluxDB 1.x lesend angebunden, inklusive Schema-Erkennung",
			"Fahrzeugprofile mit Entitätenzuordnung und Datenvorschau",
			"Fahrten automatisch erkannt – mit Etappen, Stopps, Distanz und Verbrauch",
			"Lade- und Tankstopps anhand der Füllstände erkannt und beziffert",
			"Fahrten zusammenführen, auftrennen und Etappen manuell teilen"
		],
		nextTitle: "Wie es weitergeht",
		milestones: [{
			id: "M3",
			title: "Karte & Matching",
			text: "Strecken auf einer OSM-Karte zeigen und optional auf Straßen matchen."
		}, {
			id: "M4",
			title: "Feinschliff & Beta",
			text: "Dokumentation, Qualitätsprüfung und öffentliche Beta-Vorbereitung."
		}],
		vehiclesTitle: "Fahrzeuge",
		vehiclesEmpty: "Noch kein Fahrzeug konfiguriert. Füge es unter Einstellungen → Geräte & Dienste → TourMetry hinzu.",
		mappedEntities: (e) => e === 1 ? "1 Entität zugeordnet" : `${e} Entitäten zugeordnet`,
		vehicleTypes: {
			ev: "Elektroauto",
			ice: "Verbrenner",
			phev: "Plug-in-Hybrid"
		},
		previewTitle: "Datenvorschau",
		previewHint: "Live aus InfluxDB – die neuesten Messpunkte der zugeordneten Entitäten.",
		previewLoading: "Datenvorschau wird geladen …",
		previewError: "Datenvorschau konnte nicht geladen werden. Prüfe die InfluxDB-Verbindung.",
		previewRefresh: "Aktualisieren",
		previewNoData: "Noch keine Messpunkte in den letzten 30 Tagen.",
		previewRoleLabels: {
			tracker: "Standort",
			odometer: "Kilometerstand",
			battery_level: "Akkustand",
			fuel_level: "Tankfüllung"
		},
		vehicleOpen: "Fahrten anzeigen",
		tripsTitle: "Fahrten",
		tripsHint: "Aus InfluxDB erkannt – Fahrt antippen für Kennzahlen, Etappen und Stopps.",
		tripsLoading: "Fahrten werden geladen …",
		tripsSyncing: "Fahrten werden aus InfluxDB synchronisiert …",
		tripsError: "Fahrten konnten nicht geladen werden.",
		tripsSyncError: "Synchronisierung fehlgeschlagen. Prüfe die InfluxDB-Verbindung.",
		tripsEmpty: "Noch keine Fahrten gefunden. Synchronisiere erneut oder prüfe die zugeordneten Entitäten.",
		tripsSync: "Jetzt synchronisieren",
		tripsRefresh: "Aktualisieren",
		tripsLastSync: (e) => `Zuletzt synchronisiert: ${e}`,
		tripsNeverSynced: "Noch nicht synchronisiert",
		tripsLoadMore: "Weitere Fahrten laden",
		tripsLoadingMore: "Weitere Fahrten werden geladen …",
		tripsCount: (e, t) => `${e} von ${t} Fahrten`,
		tripDistance: "Distanz",
		tripConsumption: "Verbrauch",
		tripLegs: (e) => e === 1 ? "1 Etappe" : `${e} Etappen`,
		tripTotalDuration: "Gesamtdauer",
		tripDrivingDuration: "Fahrzeit",
		tripElectricConsumption: "Stromverbrauch",
		tripFuelConsumption: "Kraftstoffverbrauch",
		tripTimeline: "Etappen & Stopps",
		tripMergedBadge: "Zusammengeführt",
		tripQuality: "Hinweise",
		tripLegLabel: (e) => `Etappe ${e}`,
		tripStopLabel: "Stopp",
		tripSourceOdometer: "Kilometerstand",
		tripSourceGps: "GPS-Track",
		tripSourceMixed: "Gemischt",
		tripEstimated: "aus Füllstand × Kapazität",
		tripMergePrevious: "Mit vorheriger Fahrt verbinden",
		tripMergeNext: "Mit nächster Fahrt verbinden",
		tripSplit: "Auftrennen",
		tripStopCharging: "Ladestopp",
		tripStopRefueling: "Tankstopp",
		tripStopBoth: "Lade- & Tankstopp",
		tripApprox: "ca.",
		tripSplitAtStop: "Etappe hier trennen",
		tripSplitLegTitle: "Etappe trennen",
		tripSplitStopOptions: "Erkannte Stopps",
		tripSplitByPoint: "Oder an einem Track-Punkt:",
		tripSplitPointPlaceholder: "Punkt wählen …",
		tripSplitAtPoint: "An diesem Punkt trennen",
		tripActionError: "Aktion konnte nicht ausgeführt werden.",
		tripActionRunning: "Wird aktualisiert …",
		tripQualityLabels: {
			gps_distance_fallback: "Distanz aus GPS-Track (ohne Kilometerstand)",
			odometer_missing: "Kein Kilometerstand im Zeitraum gefunden",
			odometer_invalid: "Kilometerstand nicht plausibel – GPS-Distanz verwendet",
			level_missing: "Füllstand im Zeitraum nicht gefunden",
			capacity_missing: "Kapazität fehlt – Verbrauch nicht berechenbar",
			energy_delta_invalid: "Kein positiver Füllstandsverlust – Verbrauch nicht berechenbar",
			unit_unsupported: "Einheit der Füllstandsentität wird nicht unterstützt"
		},
		systemTitle: "System",
		labels: {
			version: "TourMetry",
			homeAssistant: "Home Assistant",
			user: "Benutzer",
			language: "Sprache"
		},
		notAvailable: "–",
		repoLink: "Projekt auf GitHub",
		footer: "M2.1 · Fahrtenanalyse & Stopps · Mit Sorgfalt für Home Assistant gebaut",
		privacyNote: "Keine Telemetrie. Deine Standortdaten bleiben in deiner Installation."
	},
	en: {
		menuLabel: "Open menu",
		eyebrow: "Home Assistant integration · Milestone 2.1",
		heroTitle: "Your trips. Clear on the map.",
		heroLead: "TourMetry turns your vehicle history in InfluxDB into a readable trip log: route, duration, distance and consumption — right inside Home Assistant.",
		statusPill: "Trip analysis active",
		statusPillError: "Data preview unavailable",
		builtTitle: "Already in place",
		builtItems: [
			"Integration and sidebar panel in Home Assistant",
			"Read-only InfluxDB 1.x connection with schema discovery",
			"Vehicle profiles with entity mapping and data preview",
			"Automatically detected trips with legs, stops, distance and consumption",
			"Charging and refueling stops detected from level changes and quantified",
			"Merge trips, split them into legs and split individual legs manually"
		],
		nextTitle: "What comes next",
		milestones: [{
			id: "M3",
			title: "Map & matching",
			text: "Show routes on an OSM map and optionally match them to roads."
		}, {
			id: "M4",
			title: "Polish & beta",
			text: "Documentation, quality review and public beta preparation."
		}],
		vehiclesTitle: "Vehicles",
		vehiclesEmpty: "No vehicle configured yet. Add one under Settings → Devices & services → TourMetry.",
		mappedEntities: (e) => e === 1 ? "1 entity mapped" : `${e} entities mapped`,
		vehicleTypes: {
			ev: "Electric vehicle",
			ice: "Combustion vehicle",
			phev: "Plug-in hybrid"
		},
		previewTitle: "Data preview",
		previewHint: "Live from InfluxDB – the latest samples of the mapped entities.",
		previewLoading: "Loading data preview …",
		previewError: "Could not load the data preview. Check the InfluxDB connection.",
		previewRefresh: "Refresh",
		previewNoData: "No samples in the last 30 days yet.",
		previewRoleLabels: {
			tracker: "Location",
			odometer: "Odometer",
			battery_level: "Battery level",
			fuel_level: "Fuel level"
		},
		vehicleOpen: "Show trips",
		tripsTitle: "Trips",
		tripsHint: "Detected from InfluxDB – tap a trip for metrics, legs and stops.",
		tripsLoading: "Loading trips …",
		tripsSyncing: "Syncing trips from InfluxDB …",
		tripsError: "Could not load trips.",
		tripsSyncError: "Sync failed. Check the InfluxDB connection.",
		tripsEmpty: "No trips found yet. Sync again or check the mapped entities.",
		tripsSync: "Sync now",
		tripsRefresh: "Refresh",
		tripsLastSync: (e) => `Last synced: ${e}`,
		tripsNeverSynced: "Not synced yet",
		tripsLoadMore: "Load more trips",
		tripsLoadingMore: "Loading more trips …",
		tripsCount: (e, t) => `${e} of ${t} trips`,
		tripDistance: "Distance",
		tripConsumption: "Consumption",
		tripLegs: (e) => e === 1 ? "1 leg" : `${e} legs`,
		tripTotalDuration: "Total duration",
		tripDrivingDuration: "Driving time",
		tripElectricConsumption: "Electric consumption",
		tripFuelConsumption: "Fuel consumption",
		tripTimeline: "Legs & stops",
		tripMergedBadge: "Merged",
		tripQuality: "Notes",
		tripLegLabel: (e) => `Leg ${e}`,
		tripStopLabel: "Stop",
		tripSourceOdometer: "Odometer",
		tripSourceGps: "GPS track",
		tripSourceMixed: "Mixed",
		tripEstimated: "from level × capacity",
		tripMergePrevious: "Merge with previous trip",
		tripMergeNext: "Merge with next trip",
		tripSplit: "Split into legs",
		tripStopCharging: "Charging stop",
		tripStopRefueling: "Refueling stop",
		tripStopBoth: "Charging & refueling stop",
		tripApprox: "approx.",
		tripSplitAtStop: "Split leg here",
		tripSplitLegTitle: "Split leg",
		tripSplitStopOptions: "Detected stops",
		tripSplitByPoint: "Or at a track point:",
		tripSplitPointPlaceholder: "Choose point …",
		tripSplitAtPoint: "Split at this point",
		tripActionError: "Action failed.",
		tripActionRunning: "Updating …",
		tripQualityLabels: {
			gps_distance_fallback: "Distance from GPS track (no odometer)",
			odometer_missing: "No odometer reading found in range",
			odometer_invalid: "Odometer implausible – using GPS distance",
			level_missing: "Level reading missing in range",
			capacity_missing: "Capacity missing – consumption unavailable",
			energy_delta_invalid: "No positive level drop – consumption unavailable",
			unit_unsupported: "Mapped level entity unit is not supported"
		},
		systemTitle: "System",
		labels: {
			version: "TourMetry",
			homeAssistant: "Home Assistant",
			user: "User",
			language: "Language"
		},
		notAvailable: "–",
		repoLink: "Project on GitHub",
		footer: "M2.1 · trip analysis & stops · built with care for Home Assistant",
		privacyNote: "No telemetry. Your location data stays in your installation."
	}
}, ot = B`
  <svg class="brand-mark" viewBox="0 0 40 40" aria-hidden="true">
    <defs>
      <linearGradient id="tm-brand-gradient" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#0f9f8f"></stop>
        <stop offset="1" stop-color="#2f6fed"></stop>
      </linearGradient>
    </defs>
    <rect x="1" y="1" width="38" height="38" rx="12" fill="url(#tm-brand-gradient)"></rect>
    <path
      d="M11 27.5 C15 27.5 14.5 13 20.5 13 C26 13 24.5 25.5 29.5 25.5"
      fill="none"
      stroke="white"
      stroke-width="2.4"
      stroke-linecap="round"
      stroke-dasharray="1 5.2"
    ></path>
    <circle cx="11" cy="27.5" r="3" fill="white"></circle>
    <circle cx="29.5" cy="25.5" r="3" fill="white" fill-opacity="0.9"></circle>
  </svg>
`, st = B`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 7h16M4 12h16M4 17h16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  </svg>
`, ct = B`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"></path>
  </svg>
`, lt = B`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="6" cy="18" r="2.2" fill="none" stroke="currentColor" stroke-width="2"></circle>
    <circle cx="18" cy="6" r="2.2" fill="none" stroke="currentColor" stroke-width="2"></circle>
    <path d="M8.2 18H13a3 3 0 0 0 0-6h-2a3 3 0 0 1 0-6h4.6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  </svg>
`, ut = B`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M3 12h4l2.2-6 4.2 12 2.4-6H21" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  </svg>
`, dt = B`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 15.5V12l2-5h12l2 5v3.5a1 1 0 0 1-1 1h-1.2a1.8 1.8 0 0 1-3.6 0H9.8a1.8 1.8 0 0 1-3.6 0H5a1 1 0 0 1-1-1Z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"></path>
    <path d="M6.3 12h11.4" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"></path>
  </svg>
`, $ = class extends Z {
	static properties = {
		hass: { attribute: !1 },
		narrow: { type: Boolean },
		panel: { attribute: !1 },
		vehicles: { state: !0 },
		_preview: { state: !0 },
		_previewLoading: { state: !0 },
		_previewError: { state: !0 },
		_selectedVehicleId: { state: !0 },
		_journeys: { state: !0 },
		_journeysLoading: { state: !0 },
		_journeysLoadingMore: { state: !0 },
		_journeysError: { state: !0 },
		_journeysTotal: { state: !0 },
		_journeysHasMore: { state: !0 },
		_lastSync: { state: !0 },
		_syncRunning: { state: !0 },
		_syncError: { state: !0 },
		_selectedJourneyId: { state: !0 },
		_journeyDetail: { state: !0 },
		_journeyDetailLoading: { state: !0 },
		_journeyDetailError: { state: !0 },
		_journeyActionRunning: { state: !0 },
		_journeyActionError: { state: !0 },
		_splitPointLegId: { state: !0 },
		_splitPointValue: { state: !0 }
	};
	_vehiclesRequested = !1;
	_journeysRequestId = 0;
	_autoSyncAttempted = /* @__PURE__ */ new Set();
	static styles = o`
    :host {
      --tm-teal: #0f9f8f;
      --tm-blue: #2f6fed;
      --tm-teal-soft: rgba(15, 159, 143, 0.13);
      --tm-blue-soft: rgba(47, 111, 237, 0.12);
      --tm-border: var(--divider-color, rgba(100, 116, 139, 0.22));
      --tm-muted: var(--secondary-text-color, #5b6773);
      display: block;
      min-height: 100vh;
      color: var(--primary-text-color, #1f2933);
      background:
        radial-gradient(1100px 520px at 88% -8%, rgba(47, 111, 237, 0.1), transparent 62%),
        radial-gradient(900px 480px at -6% 8%, rgba(15, 159, 143, 0.12), transparent 58%),
        var(--primary-background-color, #f3f6f8);
      font-family: var(
        --paper-font-body1_-_font-family,
        "Segoe UI",
        Roboto,
        "Helvetica Neue",
        Arial,
        sans-serif
      );
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }

    *,
    *::before,
    *::after {
      box-sizing: border-box;
    }

    .page {
      width: min(1120px, 100%);
      margin: 0 auto;
      padding: 20px clamp(18px, 4vw, 40px) 32px;
    }

    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .topbar-start {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }

    .brand {
      display: inline-flex;
      align-items: center;
      gap: 11px;
      color: inherit;
      text-decoration: none;
      border-radius: 12px;
    }

    .brand-mark {
      display: block;
      width: 38px;
      height: 38px;
      flex: none;
      filter: drop-shadow(0 6px 12px rgba(47, 111, 237, 0.2));
    }

    .wordmark {
      font-size: 1.14rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      white-space: nowrap;
    }

    .wordmark strong {
      font-weight: 800;
      background: linear-gradient(100deg, var(--tm-teal), var(--tm-blue));
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
    }

    .stage-pill {
      flex: none;
      padding: 5px 11px;
      border: 1px solid var(--tm-border);
      border-radius: 999px;
      color: var(--tm-muted);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.11em;
    }

    .icon-button {
      display: grid;
      place-items: center;
      width: 40px;
      height: 40px;
      padding: 0;
      border: 0;
      border-radius: 12px;
      color: inherit;
      background: transparent;
      cursor: pointer;
      flex: none;
    }

    .icon-button:hover {
      background: rgba(127, 127, 127, 0.12);
    }

    .icon-button svg {
      width: 24px;
      height: 24px;
    }

    .hero {
      padding: clamp(30px, 5vw, 58px) 0 clamp(26px, 3.5vw, 38px);
    }

    .eyebrow {
      margin: 0 0 14px;
      color: var(--tm-teal);
      font-size: 0.76rem;
      font-weight: 750;
      letter-spacing: 0.13em;
      text-transform: uppercase;
    }

    h1 {
      max-width: 850px;
      margin: 0;
      font-size: clamp(2.25rem, 5.4vw, 4rem);
      font-weight: 800;
      line-height: 1.03;
      letter-spacing: -0.038em;
    }

    .lead {
      max-width: 720px;
      margin: 18px 0 0;
      color: var(--tm-muted);
      font-size: clamp(1rem, 1.6vw, 1.16rem);
    }

    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 24px;
    }

    .status-pill,
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-height: 32px;
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 650;
    }

    .status-pill {
      color: var(--primary-text-color, #1f2933);
      background: var(--tm-teal-soft);
      border: 1px solid rgba(15, 159, 143, 0.22);
    }

    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--tm-teal);
      box-shadow: 0 0 0 4px rgba(15, 159, 143, 0.14);
    }

    .status-pill.error {
      background: rgba(179, 38, 30, 0.1);
      border-color: rgba(179, 38, 30, 0.25);
    }

    .status-pill.error .status-dot {
      background: var(--error-color, #b3261e);
      box-shadow: 0 0 0 4px rgba(179, 38, 30, 0.14);
    }

    .chip {
      color: var(--tm-muted);
      border: 1px solid var(--tm-border);
      background: color-mix(in srgb, var(--card-background-color, #ffffff) 55%, transparent);
    }

    .grid {
      display: grid;
      grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
      gap: 18px;
    }

    .card {
      padding: clamp(20px, 2.6vw, 28px);
      border: 1px solid var(--tm-border);
      border-radius: 20px;
      background: var(--card-background-color, #ffffff);
      box-shadow: var(--ha-card-box-shadow, 0 14px 36px rgba(15, 23, 42, 0.055));
    }

    .wide-card {
      grid-column: 1 / -1;
    }

    .card-heading {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .card-heading h2 {
      margin: 0;
      font-size: 1.02rem;
      font-weight: 750;
      letter-spacing: -0.01em;
    }

    .card-icon {
      display: grid;
      place-items: center;
      width: 34px;
      height: 34px;
      flex: none;
      border-radius: 11px;
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .card-icon.next-icon {
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
    }

    .card-icon.system-icon {
      background: rgba(127, 127, 127, 0.12);
      color: var(--tm-muted);
    }

    .card-icon.vehicle-icon {
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .card-icon svg {
      width: 18px;
      height: 18px;
    }

    .check-list {
      display: grid;
      gap: 12px;
      margin: 20px 0 0;
      padding: 0;
      list-style: none;
    }

    .check-list li {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      font-size: 0.96rem;
    }

    .check {
      display: grid;
      place-items: center;
      width: 21px;
      height: 21px;
      flex: none;
      margin-top: 1px;
      border-radius: 50%;
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .check svg {
      width: 13px;
      height: 13px;
    }

    .milestones {
      display: grid;
      gap: 16px;
      margin: 20px 0 0;
      padding: 0;
      list-style: none;
    }

    .milestones li {
      display: grid;
      grid-template-columns: auto minmax(0, 1fr);
      gap: 12px;
    }

    .milestone-id {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 34px;
      height: 26px;
      margin-top: 1px;
      padding: 0 8px;
      border: 1px solid rgba(47, 111, 237, 0.2);
      border-radius: 999px;
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
      font-size: 0.72rem;
      font-weight: 800;
      letter-spacing: 0.05em;
    }

    .milestones h3 {
      margin: 0 0 2px;
      font-size: 0.96rem;
      font-weight: 700;
    }

    .milestones p {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.9rem;
    }

    .vehicle-list {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 12px;
      margin-top: 20px;
    }

    .vehicle-item {
      padding: 14px 16px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .vehicle-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .vehicle-name {
      font-size: 0.98rem;
      font-weight: 750;
      overflow-wrap: anywhere;
    }

    .vehicle-tag {
      display: inline-flex;
      align-items: center;
      min-height: 24px;
      padding: 2px 9px;
      border: 1px solid rgba(15, 159, 143, 0.24);
      border-radius: 999px;
      background: var(--tm-teal-soft);
      color: var(--primary-text-color, #1f2933);
      font-size: 0.72rem;
      font-weight: 700;
    }

    .vehicle-meta,
    .empty-state {
      margin: 8px 0 0;
      color: var(--tm-muted);
      font-size: 0.88rem;
    }

    .empty-state {
      margin-top: 18px;
    }

    .vehicle-item.selected {
      border-color: var(--tm-teal);
      box-shadow: 0 0 0 1px var(--tm-teal);
    }

    .vehicle-preview-button,
    .ghost-button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 32px;
      padding: 4px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 999px;
      background: transparent;
      color: var(--tm-teal);
      font: inherit;
      font-size: 0.78rem;
      font-weight: 700;
      cursor: pointer;
    }

    .vehicle-preview-button {
      margin-top: 12px;
    }

    .vehicle-preview-button:hover,
    .ghost-button:hover {
      background: var(--tm-teal-soft);
    }

    .preview-panel {
      margin-top: 20px;
      padding-top: 18px;
      border-top: 1px solid var(--tm-border);
    }

    .preview-head {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px 16px;
    }

    .preview-head h3 {
      margin: 0;
      font-size: 0.96rem;
      font-weight: 750;
    }

    .preview-head p {
      margin: 4px 0 0;
      color: var(--tm-muted);
      font-size: 0.84rem;
    }

    .preview-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin-top: 14px;
    }

    .preview-role {
      padding: 13px 15px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .preview-role-head {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 4px 10px;
    }

    .preview-role-name {
      font-size: 0.88rem;
      font-weight: 750;
    }

    .preview-measurement {
      color: var(--tm-muted);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.74rem;
      overflow-wrap: anywhere;
    }

    .sample-list {
      display: grid;
      gap: 6px;
      margin: 10px 0 0;
      padding: 0;
      list-style: none;
    }

    .sample-list li {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 4px 10px;
      font-size: 0.8rem;
    }

    .sample-time {
      color: var(--tm-muted);
      font-variant-numeric: tabular-nums;
    }

    .sample-value {
      font-weight: 650;
      font-variant-numeric: tabular-nums;
      overflow-wrap: anywhere;
    }

    .preview-status,
    .preview-role-empty,
    .preview-role-error {
      margin: 8px 0 0;
      color: var(--tm-muted);
      font-size: 0.84rem;
    }

    .preview-panel > .preview-status {
      margin: 0;
    }

    .preview-panel > .ghost-button {
      margin-top: 10px;
    }

    .preview-error,
    .preview-role-error {
      color: var(--error-color, #b3261e);
    }

    .ghost-button:disabled {
      opacity: 0.55;
      cursor: default;
    }

    .trips-panel {
      margin-top: 20px;
    }

    .trips-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px 16px;
    }

    .trips-head p {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.88rem;
    }

    .trips-status {
      margin: 10px 0 0;
      color: var(--tm-muted);
      font-size: 0.86rem;
    }

    .trips-error {
      color: var(--error-color, #b3261e);
    }

    .trips-empty {
      display: grid;
      gap: 10px;
      justify-items: flex-start;
      margin-top: 16px;
    }

    .trips-empty p {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.9rem;
    }

    .journey-groups {
      display: grid;
      gap: 18px;
      margin-top: 16px;
    }

    .day-group {
      display: grid;
      gap: 8px;
    }

    .day-heading {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.72rem;
      font-weight: 750;
      letter-spacing: 0.09em;
      text-transform: uppercase;
    }

    .journey-list {
      display: grid;
      gap: 8px;
    }

    .journey-entry {
      display: grid;
      gap: 8px;
    }

    .journey-item {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px 18px;
      width: 100%;
      padding: 12px 14px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
      color: inherit;
      font: inherit;
      text-align: left;
      cursor: pointer;
    }

    .journey-item:hover {
      border-color: color-mix(in srgb, var(--tm-teal) 55%, var(--tm-border));
      background: var(--tm-teal-soft);
    }

    .journey-item.selected {
      border-color: var(--tm-teal);
      box-shadow: 0 0 0 1px var(--tm-teal);
    }

    .journey-main {
      display: grid;
      gap: 2px;
      min-width: 150px;
    }

    .journey-time {
      font-size: 0.95rem;
      font-weight: 750;
      font-variant-numeric: tabular-nums;
    }

    .journey-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .journey-badge {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
      font-size: 0.7rem;
      font-weight: 700;
    }

    .journey-metrics {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: flex-end;
      gap: 6px 16px;
    }

    .journey-metric {
      display: grid;
      gap: 1px;
      min-width: 74px;
    }

    .journey-metric-label {
      color: var(--tm-muted);
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }

    .journey-metric-value {
      font-size: 0.9rem;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }

    .trip-detail {
      padding: 14px 16px 16px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 38%,
        transparent
      );
    }

    .trip-detail > .trips-status {
      margin: 0 0 10px;
    }

    .trip-detail-head {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px 16px;
    }

    .trip-detail-head h3 {
      margin: 0;
      font-size: 1rem;
      font-weight: 750;
    }

    .trip-detail-sub {
      margin: 4px 0 0;
      color: var(--tm-muted);
      font-size: 0.84rem;
    }

    .trip-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }

    .metric-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 10px;
      margin-top: 14px;
    }

    .metric-tile {
      padding: 12px 14px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .metric-label {
      color: var(--tm-muted);
      font-size: 0.69rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .metric-value {
      margin-top: 3px;
      font-size: 1.02rem;
      font-weight: 750;
      font-variant-numeric: tabular-nums;
      overflow-wrap: anywhere;
    }

    .metric-sub {
      margin-top: 2px;
      color: var(--tm-muted);
      font-size: 0.78rem;
      overflow-wrap: anywhere;
    }

    .trip-quality {
      margin-top: 14px;
      padding: 10px 12px;
      border: 1px solid rgba(47, 111, 237, 0.16);
      border-radius: 12px;
      background: rgba(47, 111, 237, 0.08);
    }

    .trip-quality h4,
    .trip-timeline h4 {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.76rem;
      font-weight: 750;
      letter-spacing: 0.05em;
      text-transform: uppercase;
    }

    .trip-quality ul {
      margin: 6px 0 0;
      padding-left: 18px;
      color: var(--tm-muted);
      font-size: 0.83rem;
    }

    .trip-timeline {
      margin-top: 16px;
    }

    .timeline {
      display: grid;
      gap: 8px;
      margin-top: 8px;
    }

    .timeline-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 14px;
      padding: 9px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 12px;
      font-size: 0.84rem;
    }

    .timeline-row.stop-row {
      border-style: dashed;
      background: transparent;
      color: var(--tm-muted);
    }

    .timeline-main {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }

    .timeline-kind {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--tm-teal-soft);
      color: var(--primary-text-color, #1f2933);
      font-size: 0.69rem;
      font-weight: 750;
    }

    .timeline-row.stop-row .timeline-kind {
      background: rgba(127, 127, 127, 0.13);
    }

    .timeline-time {
      color: var(--tm-muted);
      font-variant-numeric: tabular-nums;
    }

    .timeline-values {
      display: flex;
      flex-wrap: wrap;
      gap: 4px 12px;
      font-weight: 650;
      font-variant-numeric: tabular-nums;
    }

    .timeline-row.stop-row .timeline-values {
      font-weight: 600;
    }

    .timeline-row.stop-row.charging .timeline-kind {
      background: rgba(15, 159, 143, 0.2);
      color: var(--tm-teal);
    }

    .timeline-row.stop-row.refueling .timeline-kind {
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
    }

    .timeline-row.stop-row.charging_refueling .timeline-kind {
      background: linear-gradient(
        100deg,
        rgba(15, 159, 143, 0.2),
        rgba(47, 111, 237, 0.18)
      );
      color: var(--tm-blue);
    }

    .small-button {
      min-height: 26px;
      padding: 2px 10px;
      font-size: 0.72rem;
    }

    .leg-stops {
      display: grid;
      gap: 6px;
    }

    .leg-split {
      margin: 2px 0 6px 14px;
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .leg-split summary {
      cursor: pointer;
      font-weight: 650;
    }

    .leg-split-section {
      margin-top: 10px;
    }

    .leg-split-label {
      display: block;
      margin-bottom: 6px;
      color: var(--tm-muted);
      font-size: 0.74rem;
      font-weight: 700;
    }

    .leg-split-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .split-point-select {
      max-width: 100%;
      min-height: 32px;
      padding: 4px 8px;
      border: 1px solid var(--tm-border);
      border-radius: 10px;
      background: var(--card-background-color, #ffffff);
      color: inherit;
      font: inherit;
      font-size: 0.8rem;
    }

    .trips-more {
      display: flex;
      justify-content: center;
      margin-top: 16px;
    }

    .day-stop-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 14px;
      margin: -2px 0 2px 14px;
      padding: 7px 12px;
      border-left: 3px solid var(--tm-border);
      border-radius: 0 12px 12px 0;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 48%,
        transparent
      );
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .day-stop-row.charging {
      border-left-color: var(--tm-teal);
      background: color-mix(in srgb, var(--tm-teal-soft) 65%, transparent);
    }

    .day-stop-row.refueling {
      border-left-color: var(--tm-blue);
      background: color-mix(in srgb, var(--tm-blue-soft) 55%, transparent);
    }

    .day-stop-row.charging_refueling {
      border-left-color: var(--tm-blue);
      background: linear-gradient(
        90deg,
        color-mix(in srgb, var(--tm-teal-soft) 65%, transparent),
        color-mix(in srgb, var(--tm-blue-soft) 55%, transparent)
      );
    }

    .day-stop-main {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .day-stop-kind {
      color: var(--primary-text-color, #1f2933);
      font-weight: 750;
    }

    .day-stop-values {
      display: flex;
      flex-wrap: wrap;
      gap: 4px 12px;
      font-variant-numeric: tabular-nums;
    }

    .system-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 20px 0 0;
    }

    .system-grid dt {
      color: var(--tm-muted);
      font-size: 0.69rem;
      font-weight: 700;
      letter-spacing: 0.09em;
      text-transform: uppercase;
    }

    .system-grid dd {
      margin: 4px 0 0;
      overflow-wrap: anywhere;
      font-size: 0.95rem;
      font-weight: 650;
      font-variant-numeric: tabular-nums;
    }

    .footer {
      display: grid;
      gap: 8px;
      margin-top: 32px;
      padding-top: 18px;
      border-top: 1px solid var(--tm-border);
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .footer p {
      margin: 0;
    }

    .footer-meta {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px 20px;
    }

    .footer-meta a {
      color: var(--tm-teal);
      font-weight: 700;
      text-decoration: none;
    }

    .footer-meta a:hover {
      text-decoration: underline;
    }

    :focus-visible {
      outline: 2px solid var(--tm-blue);
      outline-offset: 3px;
    }

    @media (max-width: 780px) {
      .grid {
        grid-template-columns: minmax(0, 1fr);
      }

      .wide-card {
        grid-column: auto;
      }

      .system-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }

    @media (max-width: 480px) {
      .page {
        padding-top: 14px;
      }

      .card {
        border-radius: 16px;
      }

      .footer-meta {
        display: grid;
      }
    }

    @media (prefers-reduced-motion: reduce) {
      * {
        scroll-behavior: auto !important;
      }
    }
  `;
	_handleMenuClick = () => {
		this.dispatchEvent(new CustomEvent("hass-toggle-menu", {
			bubbles: !0,
			composed: !0
		}));
	};
	get language() {
		return (this.hass?.locale?.language ?? this.hass?.language ?? "en").toLowerCase().startsWith("de") ? "de" : "en";
	}
	get copy() {
		return at[this.language];
	}
	updated(e) {
		super.updated(e), e.has("hass") && this.hass !== void 0 && !this._vehiclesRequested && (this._vehiclesRequested = !0, this._loadVehicles());
	}
	async _loadVehicles() {
		let e = this.hass?.callApi;
		if (typeof e != "function") this.vehicles = [];
		else {
			try {
				let t = await e.call(this.hass, "GET", "tourmetry/vehicles");
				this.vehicles = Array.isArray(t?.vehicles) ? t.vehicles : [];
			} catch {
				this.vehicles = [];
			}
			this.vehicles.length > 0 && await this._selectVehicle(this.vehicles[0].id);
		}
	}
	async _selectVehicle(e) {
		let t = this._selectedVehicleId !== e;
		this._selectedVehicleId = e, t && (this._selectedJourneyId = void 0, this._journeyDetail = void 0, this._journeyDetailError = !1, this._journeyActionError = !1, this._journeys = void 0, this._journeysTotal = void 0, this._journeysHasMore = !1, this._journeysLoadingMore = !1, this._lastSync = void 0, this._splitPointLegId = void 0, this._splitPointValue = void 0), await Promise.all([this._loadPreview(e), this._loadJourneys(e, !0)]);
	}
	async _loadPreview(e) {
		this._previewLoading = !0, this._previewError = !1;
		let t = this.hass?.callApi;
		if (typeof t != "function") this._preview = void 0, this._previewLoading = !1;
		else try {
			let n = await t.call(this.hass, "GET", `tourmetry/vehicles/${encodeURIComponent(e)}/preview`);
			if (this._selectedVehicleId !== e) return;
			this._preview = n, this._previewError = !!n?.error;
		} catch {
			this._selectedVehicleId === e && (this._preview = void 0, this._previewError = !0);
		} finally {
			this._selectedVehicleId === e && (this._previewLoading = !1);
		}
	}
	async _loadJourneys(e, t = !1, n = Q) {
		let r = ++this._journeysRequestId;
		this._journeysLoading = !0, this._journeysLoadingMore = !1, this._journeysError = !1;
		let i = this.hass?.callApi;
		if (typeof i != "function") {
			r === this._journeysRequestId && (this._journeys = [], this._journeysTotal = 0, this._journeysHasMore = !1, this._lastSync = null, this._journeysLoading = !1);
			return;
		}
		let a = !1;
		try {
			let t = await i.call(this.hass, "GET", `tourmetry/vehicles/${encodeURIComponent(e)}/journeys?limit=${n}&offset=0`);
			if (r !== this._journeysRequestId || this._selectedVehicleId !== e) return;
			if (t?.error) throw Error(t.error);
			let a = Array.isArray(t?.journeys) ? t.journeys : [], o = typeof t?.total == "number" ? t.total : a.length;
			this._journeys = a, this._journeysTotal = o, this._journeysHasMore = typeof t?.has_more == "boolean" ? t.has_more : a.length < o, this._lastSync = t?.last_sync ?? null, this._syncError = !1, this._selectedJourneyId && !a.some((e) => e.id === this._selectedJourneyId) && (this._selectedJourneyId = void 0, this._journeyDetail = void 0, this._journeyDetailLoading = !1, this._journeyDetailError = !1);
		} catch {
			a = !0, r === this._journeysRequestId && this._selectedVehicleId === e && (this._journeysError = !0);
		} finally {
			r === this._journeysRequestId && (this._journeysLoading = !1);
		}
		!a && t && r === this._journeysRequestId && this._selectedVehicleId === e && (this._journeys?.length ?? 0) === 0 && this._lastSync == null && !this._autoSyncAttempted.has(e) && (this._autoSyncAttempted.add(e), await this._syncVehicle(e));
	}
	async _refreshJourneys(e) {
		let t = this._journeys?.length ?? 0, n = Math.min(rt, Math.max(Q, t + 2));
		await this._loadJourneys(e, !1, n);
	}
	async _loadMoreJourneys() {
		let e = this._selectedVehicleId, t = this.hass?.callApi;
		if (!e || !t || this._journeysHasMore !== !0 || this._journeysLoading === !0 || this._journeysLoadingMore === !0 || this._syncRunning === !0) return;
		let n = this._journeysRequestId, r = this._journeys?.length ?? 0;
		this._journeysLoadingMore = !0, this._journeysError = !1;
		try {
			let i = await t.call(this.hass, "GET", `tourmetry/vehicles/${encodeURIComponent(e)}/journeys?limit=${Q}&offset=${r}`);
			if (n !== this._journeysRequestId || this._selectedVehicleId !== e) return;
			if (i?.error) throw Error(i.error);
			let a = Array.isArray(i?.journeys) ? i.journeys : [], o = this._journeys ?? [], s = new Set(o.map((e) => e.id)), c = a.filter((e) => !s.has(e.id));
			this._journeys = [...o, ...c], this._journeysTotal = typeof i?.total == "number" ? i.total : this._journeys.length, this._journeysHasMore = typeof i?.has_more == "boolean" ? i.has_more : this._journeys.length < this._journeysTotal;
		} catch {
			n === this._journeysRequestId && this._selectedVehicleId === e && (this._journeysError = !0);
		} finally {
			n === this._journeysRequestId && this._selectedVehicleId === e && (this._journeysLoadingMore = !1);
		}
	}
	async _syncVehicle(e) {
		if (this._syncRunning) return;
		let t = this.hass?.callApi;
		if (typeof t != "function") return;
		this._syncRunning = !0, this._syncError = !1;
		let n = !1;
		try {
			let r = await t.call(this.hass, "POST", `tourmetry/vehicles/${encodeURIComponent(e)}/sync`);
			if (r?.error) throw Error(r.error);
			n = !0, r?.last_sync && (this._lastSync = r.last_sync);
		} catch {
			this._selectedVehicleId === e && (this._syncError = !0);
		} finally {
			this._syncRunning = !1;
		}
		n && this._selectedVehicleId === e && (await this._refreshJourneys(e), this._selectedJourneyId && await this._loadJourneyDetail(this._selectedJourneyId));
	}
	async _toggleJourneyDetail(e) {
		this._journeyActionRunning !== !0 && this._syncRunning !== !0 && (this._selectedJourneyId === e ? (this._selectedJourneyId = void 0, this._journeyDetail = void 0, this._journeyDetailLoading = !1, this._journeyDetailError = !1, this._journeyActionError = !1, this._splitPointLegId = void 0, this._splitPointValue = void 0) : await this._loadJourneyDetail(e));
	}
	async _loadJourneyDetail(e) {
		this._selectedJourneyId = e, this._journeyDetailLoading = !0, this._journeyDetailError = !1, this._journeyActionError = !1, this._splitPointLegId = void 0, this._splitPointValue = void 0;
		let t = this.hass?.callApi;
		if (typeof t != "function") this._journeyDetailLoading = !1, this._journeyDetailError = !0;
		else try {
			let n = await t.call(this.hass, "GET", `tourmetry/journeys/${encodeURIComponent(e)}`);
			if (this._selectedJourneyId !== e) return;
			if (n?.error) throw Error(n.error);
			this._journeyDetail = n;
		} catch {
			this._selectedJourneyId === e && (this._journeyDetail = void 0, this._journeyDetailError = !0);
		} finally {
			this._selectedJourneyId === e && (this._journeyDetailLoading = !1);
		}
	}
	_chronologicalJourneys() {
		return [...this._journeys ?? []].sort((e, t) => e.start.localeCompare(t.start));
	}
	_neighborJourney(e) {
		let t = this._chronologicalJourneys(), n = t.findIndex((e) => e.id === this._selectedJourneyId);
		return n >= 0 ? t[n + e] : void 0;
	}
	async _mergeJourney(e) {
		let t = this._selectedJourneyId, n = this._journeyDetail, r = e < 0 ? n?.previous_journey_id : n?.next_journey_id, i = r ? { id: r } : this._neighborJourney(e), a = this._selectedVehicleId ?? n?.vehicle_id, o = this.hass?.callApi;
		if (t && i && o && !this._journeyActionRunning && !this._syncRunning) {
			this._journeyActionRunning = !0, this._journeyActionError = !1;
			try {
				let e = await o.call(this.hass, "POST", "tourmetry/journeys/merge", { journey_ids: [t, i.id] });
				if (e?.error) throw Error(e.error);
				let n = e?.journey?.id ?? t;
				a && await this._refreshJourneys(a), await this._loadJourneyDetail(n);
			} catch {
				this._journeyActionError = !0;
			} finally {
				this._journeyActionRunning = !1;
			}
		}
	}
	async _splitJourney() {
		let e = this._selectedJourneyId, t = this._selectedVehicleId ?? this._journeyDetail?.vehicle_id, n = this.hass?.callApi;
		if (e && n && !this._journeyActionRunning && !this._syncRunning) {
			this._journeyActionRunning = !0, this._journeyActionError = !1;
			try {
				let r = await n.call(this.hass, "POST", `tourmetry/journeys/${encodeURIComponent(e)}/split`);
				if (r?.error) throw Error(r.error);
				let i = r?.journeys?.[0]?.id;
				t && await this._refreshJourneys(t);
				let a = i ?? this._journeys?.[0]?.id;
				a && await this._loadJourneyDetail(a);
			} catch {
				this._journeyActionError = !0;
			} finally {
				this._journeyActionRunning = !1;
			}
		}
	}
	_handleSplitPointChange(e, t) {
		let n = t.target?.value ?? "";
		this._splitPointLegId = n ? e : void 0, this._splitPointValue = n || void 0;
	}
	async _splitLeg(e, t) {
		let n = this._selectedJourneyId, r = this._selectedVehicleId ?? this._journeyDetail?.vehicle_id, i = this.hass?.callApi;
		if (!n || !i || this._journeyActionRunning || this._syncRunning) return;
		let a = { leg_id: e };
		if (t.stopId) a.stop_id = t.stopId;
		else if (t.splitAt) a.split_at = t.splitAt;
		else return;
		this._journeyActionRunning = !0, this._journeyActionError = !1;
		try {
			let e = await i.call(this.hass, "POST", `tourmetry/journeys/${encodeURIComponent(n)}/split-leg`, a);
			if (e?.error) throw Error(e.error);
			let t = e?.journeys?.[0]?.id;
			r && await this._refreshJourneys(r), this._splitPointLegId = void 0, this._splitPointValue = void 0;
			let o = t ?? this._journeys?.[0]?.id;
			o && await this._loadJourneyDetail(o);
		} catch {
			this._journeyActionError = !0;
		} finally {
			this._journeyActionRunning = !1;
		}
	}
	_formatTimestamp(e) {
		let t = new Date(e);
		if (Number.isNaN(t.getTime())) return e;
		let n = this.language === "de" ? "de-DE" : "en-GB";
		return t.toLocaleString(n, {
			day: "2-digit",
			month: "2-digit",
			hour: "2-digit",
			minute: "2-digit"
		});
	}
	_formatSample(e, t) {
		if (e.role === "tracker") {
			let e = t.values.latitude, n = t.values.longitude;
			return typeof e == "number" && typeof n == "number" ? `${e.toFixed(5)}, ${n.toFixed(5)}` : this.copy.notAvailable;
		}
		let n = t.values.value;
		if (typeof n != "number") return n == null ? this.copy.notAvailable : String(n);
		let r = this.language === "de" ? "de-DE" : "en-GB", i = new Intl.NumberFormat(r, { maximumFractionDigits: 2 }).format(n);
		return e.unit ? `${i} ${e.unit}` : i;
	}
	_locale() {
		return this.language === "de" ? "de-DE" : "en-GB";
	}
	_imperial() {
		return this.hass?.config?.unit_system?.length === "mi";
	}
	_formatNumber(e, t = 1) {
		return new Intl.NumberFormat(this._locale(), {
			minimumFractionDigits: t,
			maximumFractionDigits: t
		}).format(e);
	}
	_formatDistance(e) {
		return typeof e != "number" || !Number.isFinite(e) ? this.copy.notAvailable : this._imperial() ? `${this._formatNumber(e / 1609.344, 1)} mi` : `${this._formatNumber(e / 1e3, 1)} km`;
	}
	_formatDuration(e) {
		if (typeof e != "number" || !Number.isFinite(e)) return this.copy.notAvailable;
		let t = Math.max(0, Math.round(e / 60));
		if (t < 1) return this.language === "de" ? "< 1 Min." : "< 1 min";
		let n = Math.floor(t / 60), r = t % 60;
		return n === 0 ? `${r} min` : r === 0 ? this.language === "de" ? `${n} Std.` : `${n} h` : this.language === "de" ? `${n} Std. ${r} Min.` : `${n} h ${r} min`;
	}
	_formatElectricConsumption(e) {
		return typeof e != "number" || !Number.isFinite(e) ? this.copy.notAvailable : this._imperial() ? `${this._formatNumber(e * 1.609344, 1)} kWh/100 mi` : `${this._formatNumber(e, 1)} kWh/100 km`;
	}
	_formatFuelConsumption(e) {
		return typeof e != "number" || !Number.isFinite(e) || e <= 0 ? this.copy.notAvailable : this._imperial() ? `${this._formatNumber(235.214583 / e, 1)} mpg` : `${this._formatNumber(e, 1)} l/100 km`;
	}
	_formatEnergy(e) {
		return `${this._formatNumber(e, 1)} kWh`;
	}
	_formatFuelVolume(e) {
		return this._imperial() ? `${this._formatNumber(e * .264172, 2)} gal` : `${this._formatNumber(e, 1)} l`;
	}
	_distanceSourceLabel(e) {
		return e === "odometer" ? this.copy.tripSourceOdometer : e === "gps" ? this.copy.tripSourceGps : e === "mixed" ? this.copy.tripSourceMixed : this.copy.notAvailable;
	}
	_formatTime(e) {
		let t = new Date(e);
		return Number.isNaN(t.getTime()) ? e : t.toLocaleTimeString(this._locale(), {
			hour: "2-digit",
			minute: "2-digit"
		});
	}
	_formatDayHeading(e) {
		let t = new Date(e);
		if (Number.isNaN(t.getTime())) return e;
		let n = t.toLocaleDateString(this._locale(), {
			weekday: "long",
			day: "2-digit",
			month: "long",
			year: "numeric"
		});
		return n.charAt(0).toUpperCase() + n.slice(1);
	}
	_dayKey(e) {
		let t = new Date(e);
		if (Number.isNaN(t.getTime())) return e.slice(0, 10);
		let n = String(t.getMonth() + 1).padStart(2, "0"), r = String(t.getDate()).padStart(2, "0");
		return `${t.getFullYear()}-${n}-${r}`;
	}
	_formatJourneyRange(e) {
		let t = new Date(e.start), n = new Date(e.end);
		return Number.isNaN(t.getTime()) || Number.isNaN(n.getTime()) ? `${e.start} – ${e.end}` : this._dayKey(e.start) === this._dayKey(e.end) ? `${this._formatDayHeading(e.start)} · ${this._formatTime(e.start)} – ${this._formatTime(e.end)}` : `${this._formatTimestamp(e.start)} – ${this._formatTimestamp(e.end)}`;
	}
	_journeyConsumption(e) {
		let t = [];
		return typeof e.electric_consumption_kwh_100km == "number" && Number.isFinite(e.electric_consumption_kwh_100km) && t.push(this._formatElectricConsumption(e.electric_consumption_kwh_100km)), typeof e.fuel_consumption_l_100km == "number" && Number.isFinite(e.fuel_consumption_l_100km) && t.push(this._formatFuelConsumption(e.fuel_consumption_l_100km)), t.length > 0 ? t.join(" · ") : this.copy.notAvailable;
	}
	_legConsumption(e) {
		let t = [];
		return typeof e.electric_consumption_kwh_100km == "number" && Number.isFinite(e.electric_consumption_kwh_100km) && t.push(this._formatElectricConsumption(e.electric_consumption_kwh_100km)), typeof e.fuel_consumption_l_100km == "number" && Number.isFinite(e.fuel_consumption_l_100km) && t.push(this._formatFuelConsumption(e.fuel_consumption_l_100km)), t.length > 0 ? t.join(" · ") : this.copy.notAvailable;
	}
	_stopKindLabel(e) {
		return e.kind === "charging" ? this.copy.tripStopCharging : e.kind === "refueling" ? this.copy.tripStopRefueling : e.kind === "charging_refueling" ? this.copy.tripStopBoth : this.copy.tripStopLabel;
	}
	_stopKindClass(e) {
		return e.kind === "charging" || e.kind === "refueling" || e.kind === "charging_refueling" ? e.kind : "stop";
	}
	_isServiceStop(e) {
		return e.kind === "charging" || e.kind === "refueling" || e.kind === "charging_refueling";
	}
	_isNotableStop(e) {
		return e.kind !== void 0 && e.kind !== "stop" || e.duration_s >= it;
	}
	_formatStopRange(e) {
		return this._dayKey(e.start) === this._dayKey(e.end) ? `${this._formatTime(e.start)} – ${this._formatTime(e.end)}` : `${this._formatTimestamp(e.start)} – ${this._formatTimestamp(e.end)}`;
	}
	_stopValues(e) {
		let t = [];
		if (typeof e.electric_gain_kwh == "number" && Number.isFinite(e.electric_gain_kwh)) {
			let n = typeof e.electric_gain_pct == "number" ? ` (${this._formatNumber(e.electric_gain_pct, 0)} %)` : "";
			t.push(`+${this._formatEnergy(e.electric_gain_kwh)}${n}`);
		} else typeof e.electric_gain_pct == "number" && Number.isFinite(e.electric_gain_pct) && t.push(`+${this._formatNumber(e.electric_gain_pct, 0)} %`);
		if (typeof e.fuel_gain_l == "number" && Number.isFinite(e.fuel_gain_l)) {
			let n = typeof e.fuel_gain_pct == "number" ? ` (${this._formatNumber(e.fuel_gain_pct, 0)} %)` : "";
			t.push(`+${this._formatFuelVolume(e.fuel_gain_l)}${n}`);
		} else typeof e.fuel_gain_pct == "number" && Number.isFinite(e.fuel_gain_pct) && t.push(`+${this._formatNumber(e.fuel_gain_pct, 0)} %`);
		return typeof e.charging_power_kw == "number" && Number.isFinite(e.charging_power_kw) && t.push(`${this.copy.tripApprox} ${this._formatNumber(e.charging_power_kw, 0)} kW`), t.push(this._formatDuration(e.duration_s)), t;
	}
	_journeyShowsElectric(e) {
		let t = e.vehicle_type ?? this.vehicles?.find((t) => t.id === e.vehicle_id)?.vehicle_type ?? "";
		return t === "ev" || t === "phev" || (e.legs ?? []).some((e) => e.electric_energy_kwh != null || e.electric_consumption_kwh_100km != null);
	}
	_journeyShowsFuel(e) {
		let t = e.vehicle_type ?? this.vehicles?.find((t) => t.id === e.vehicle_id)?.vehicle_type ?? "";
		return t === "ice" || t === "phev" || (e.legs ?? []).some((e) => e.fuel_consumed_l != null || e.fuel_consumption_l_100km != null);
	}
	_renderPreview() {
		let e = this.copy;
		if (this._previewLoading) return z`
        <div class="preview-panel">
          <p class="preview-status">${e.previewLoading}</p>
        </div>
      `;
		if (this._previewError) return z`
        <div class="preview-panel">
          <p class="preview-status preview-error">${e.previewError}</p>
          ${this._selectedVehicleId ? z`
                <button
                  class="ghost-button"
                  type="button"
                  @click=${() => void this._loadPreview(this._selectedVehicleId ?? "")}
                >
                  ${e.previewRefresh}
                </button>
              ` : H}
        </div>
      `;
		let t = this._preview?.roles ?? [];
		return !this._preview || t.length === 0 ? H : z`
      <div class="preview-panel">
        <div class="preview-head">
          <div>
            <h3>${e.previewTitle}</h3>
            <p>${e.previewHint}</p>
          </div>
          <button
            class="ghost-button"
            type="button"
            @click=${() => this._selectedVehicleId && void this._loadPreview(this._selectedVehicleId)}
          >
            ${e.previewRefresh}
          </button>
        </div>
        <div class="preview-grid">
          ${t.map((t) => {
			let n = e.previewRoleLabels[t.role] ?? t.role, r = t.samples ?? [];
			return z`
              <div class="preview-role">
                <div class="preview-role-head">
                  <span class="preview-role-name">${n}</span>
                  <span class="preview-measurement"
                    >${t.measurement ?? ""}</span
                  >
                </div>
                ${t.error ? z`<p class="preview-role-error">${t.error}</p>` : r.length === 0 ? z`<p class="preview-role-empty">${e.previewNoData}</p>` : z`
                        <ul class="sample-list">
                          ${r.map((e) => z`
                              <li>
                                <span class="sample-time"
                                  >${this._formatTimestamp(e.timestamp)}</span
                                >
                                <span class="sample-value"
                                  >${this._formatSample(t, e)}</span
                                >
                              </li>
                            `)}
                        </ul>
                      `}
              </div>
            `;
		})}
        </div>
      </div>
    `;
	}
	_renderVehicles() {
		let e = this.copy, t = this.vehicles ?? [];
		return t.length === 0 ? z`<p class="empty-state">${e.vehiclesEmpty}</p>` : z`
      <div class="vehicle-list">
        ${t.map((t) => {
			let n = e.vehicleTypes[t.vehicle_type ?? ""] ?? t.vehicle_type ?? "", r = [];
			typeof t.usable_battery_kwh == "number" && t.usable_battery_kwh > 0 && r.push(`${t.usable_battery_kwh} kWh`), typeof t.tank_capacity_l == "number" && t.tank_capacity_l > 0 && r.push(`${t.tank_capacity_l} l`);
			let i = Object.keys(t.roles ?? {}).length, a = this._selectedVehicleId === t.id;
			return z`
            <div class="vehicle-item ${a ? "selected" : ""}">
              <div class="vehicle-head">
                <span class="vehicle-name">${t.name}</span>
                ${n ? z`<span class="vehicle-tag">${n}</span>` : H}
              </div>
              <p class="vehicle-meta">
                ${e.mappedEntities(i)}${r.length > 0 ? ` · ${r.join(" · ")}` : ""}
              </p>
              <button
                class="vehicle-preview-button"
                type="button"
                aria-pressed=${a ? "true" : "false"}
                @click=${() => void this._selectVehicle(t.id)}
              >
                ${e.vehicleOpen}
              </button>
            </div>
          `;
		})}
      </div>
      ${this._renderPreview()}
    `;
	}
	_renderExpandedJourney(e) {
		let t = this.copy, n = this._journeyDetail;
		return this._journeyDetailLoading === !0 && n?.id !== e ? z`
        <div class="trip-detail">
          ${this._journeyActionRunning === !0 ? z`<p class="trips-status">${t.tripActionRunning}</p>` : H}
          <p class="trips-status">${t.tripsLoading}</p>
        </div>
      ` : this._journeyDetailError === !0 ? z`
        <div class="trip-detail">
          <p class="trips-status trips-error">${t.tripsError}</p>
        </div>
      ` : n?.id === e ? this._renderJourneyDetail(n) : H;
	}
	_renderJourneyDetail(e) {
		let t = this.copy, n = e.previous_journey_id ?? this._neighborJourney(-1)?.id ?? null, r = e.next_journey_id ?? this._neighborJourney(1)?.id ?? null, i = [...e.legs ?? []].sort((e, t) => e.start.localeCompare(t.start)), a = e.stops ?? [], o = [...new Set(e.quality ?? [])].map((e) => t.tripQualityLabels[e] ?? e), s = this._journeyShowsElectric(e), c = this._journeyShowsFuel(e), l = this._journeyActionRunning === !0 || this._syncRunning === !0, u = n !== null || r !== null, d = e.merged === !0 || i.length > 1;
		return z`
      <div class="trip-detail">
        ${this._journeyActionRunning === !0 ? z`<p class="trips-status">${t.tripActionRunning}</p>` : H}
        ${this._journeyActionError === !0 ? z`<p class="trips-status trips-error">
              ${t.tripActionError}
            </p>` : H}
        <div class="trip-detail-head">
          <div>
            <h3>${this._formatJourneyRange(e)}</h3>
            <p class="trip-detail-sub">
              ${e.vehicle_name ?? ""}
              ${e.merged ? z`<span class="journey-badge"
                    >${t.tripMergedBadge}</span
                  >` : H}
            </p>
          </div>
        </div>

        ${u || d ? z`
              <div class="trip-actions">
                ${n === null ? H : z`
                      <button
                        class="ghost-button"
                        type="button"
                        ?disabled=${l}
                        @click=${() => void this._mergeJourney(-1)}
                      >
                        ${t.tripMergePrevious}
                      </button>
                    `}
                ${r === null ? H : z`
                      <button
                        class="ghost-button"
                        type="button"
                        ?disabled=${l}
                        @click=${() => void this._mergeJourney(1)}
                      >
                        ${t.tripMergeNext}
                      </button>
                    `}
                ${d ? z`
                      <button
                        class="ghost-button"
                        type="button"
                        ?disabled=${l}
                        @click=${() => void this._splitJourney()}
                      >
                        ${t.tripSplit}
                      </button>
                    ` : H}
              </div>
            ` : H}

        <div class="metric-grid">
          <div class="metric-tile">
            <div class="metric-label">${t.tripDistance}</div>
            <div class="metric-value">
              ${this._formatDistance(e.distance_m)}
            </div>
            <div class="metric-sub">
              ${this._distanceSourceLabel(e.distance_source)}
            </div>
          </div>
          <div class="metric-tile">
            <div class="metric-label">${t.tripTotalDuration}</div>
            <div class="metric-value">
              ${this._formatDuration(e.total_duration_s)}
            </div>
          </div>
          <div class="metric-tile">
            <div class="metric-label">${t.tripDrivingDuration}</div>
            <div class="metric-value">
              ${this._formatDuration(e.driving_duration_s)}
            </div>
          </div>
          ${s ? z`
                <div class="metric-tile">
                  <div class="metric-label">
                    ${t.tripElectricConsumption}
                  </div>
                  <div class="metric-value">
                    ${this._formatElectricConsumption(e.electric_consumption_kwh_100km)}
                  </div>
                  <div class="metric-sub">
                    ${typeof e.electric_energy_kwh == "number" ? this._formatEnergy(e.electric_energy_kwh) : t.notAvailable}${e.electric_estimated ? ` · ${t.tripEstimated}` : ""}
                  </div>
                </div>
              ` : H}
          ${c ? z`
                <div class="metric-tile">
                  <div class="metric-label">${t.tripFuelConsumption}</div>
                  <div class="metric-value">
                    ${this._formatFuelConsumption(e.fuel_consumption_l_100km)}
                  </div>
                  <div class="metric-sub">
                    ${typeof e.fuel_consumed_l == "number" ? this._formatFuelVolume(e.fuel_consumed_l) : t.notAvailable}${e.fuel_estimated ? ` · ${t.tripEstimated}` : ""}
                  </div>
                </div>
              ` : H}
        </div>

        ${o.length > 0 ? z`
              <div class="trip-quality">
                <h4>${t.tripQuality}</h4>
                <ul>
                  ${o.map((e) => z`<li>${e}</li>`)}
                </ul>
              </div>
            ` : H}
        ${i.length > 0 ? z`
              <div class="trip-timeline">
                <h4>${t.tripTimeline}</h4>
                <div class="timeline">
                  ${i.map((e, n) => {
			let r = (e.stops ?? []).filter((e) => this._isNotableStop(e)), o = (e.track ?? []).slice(1, -2);
			return z`
                      <div class="timeline-row">
                        <div class="timeline-main">
                          <span class="timeline-kind"
                            >${t.tripLegLabel(n + 1)}</span
                          >
                          <span class="timeline-time"
                            >${this._formatTime(e.start)} –
                            ${this._formatTime(e.end)}</span
                          >
                        </div>
                        <div class="timeline-values">
                          <span>${this._formatDistance(e.distance_m)}</span>
                          <span>${this._formatDuration(e.duration_s)}</span>
                          <span>${this._legConsumption(e)}</span>
                        </div>
                      </div>
                      ${r.length > 0 || o.length > 0 ? z`
                            <details class="leg-split">
                              <summary>${t.tripSplitLegTitle}</summary>
                              ${r.length > 0 ? z`
                                    <div class="leg-split-section">
                                      <span class="leg-split-label"
                                        >${t.tripSplitStopOptions}</span
                                      >
                                      <div class="leg-stops">
                                        ${r.map((n) => z`
                                            <div
                                              class="timeline-row stop-row leg-stop-row ${this._stopKindClass(n)}"
                                            >
                                              <div class="timeline-main">
                                                <span class="timeline-kind"
                                                  >${this._stopKindLabel(n)}</span
                                                >
                                                <span class="timeline-time"
                                                  >${this._formatStopRange(n)}</span
                                                >
                                              </div>
                                              <div class="timeline-values">
                                                ${this._stopValues(n).map((e) => z`<span>${e}</span>`)}
                                                ${n.id ? z`
                                                      <button
                                                        class="ghost-button small-button"
                                                        type="button"
                                                        ?disabled=${l}
                                                        @click=${() => void this._splitLeg(e.id, { stopId: n.id ?? void 0 })}
                                                      >
                                                        ${t.tripSplitAtStop}
                                                      </button>
                                                    ` : H}
                                              </div>
                                            </div>
                                          `)}
                                      </div>
                                    </div>
                                  ` : H}
                              ${o.length > 0 ? z`
                                    <div class="leg-split-section">
                                      <span class="leg-split-label"
                                        >${t.tripSplitByPoint}</span
                                      >
                                      <div class="leg-split-controls">
                                        <select
                                          class="split-point-select"
                                          @change=${(t) => this._handleSplitPointChange(e.id, t)}
                                        >
                                          <option value="">
                                            ${t.tripSplitPointPlaceholder}
                                          </option>
                                          ${o.map((t) => {
				let n = t[0];
				return z`
                                              <option
                                                value=${n}
                                                ?selected=${this._splitPointLegId === e.id && this._splitPointValue === n}
                                              >
                                                ${this._formatTime(n)} ·
                                                ${t[1].toFixed(5)},
                                                ${t[2].toFixed(5)}
                                              </option>
                                            `;
			})}
                                        </select>
                                        <button
                                          class="ghost-button small-button"
                                          type="button"
                                          ?disabled=${l || this._splitPointLegId !== e.id || !this._splitPointValue}
                                          @click=${() => this._splitLeg(e.id, { splitAt: this._splitPointValue ?? void 0 })}
                                        >
                                          ${t.tripSplitAtPoint}
                                        </button>
                                      </div>
                                    </div>
                                  ` : H}
                            </details>
                          ` : H}
                      ${n < i.length - 1 && a[n] ? z`
                            <div
                              class="timeline-row stop-row ${this._stopKindClass(a[n])}"
                            >
                              <div class="timeline-main">
                                <span class="timeline-kind"
                                  >${this._stopKindLabel(a[n])}</span
                                >
                                <span class="timeline-time"
                                  >${this._formatStopRange(a[n])}</span
                                >
                              </div>
                              <div class="timeline-values">
                                ${this._stopValues(a[n]).map((e) => z`<span>${e}</span>`)}
                              </div>
                            </div>
                          ` : H}
                    `;
		})}
                </div>
              </div>
            ` : H}
      </div>
    `;
	}
	_renderJourneys() {
		let e = this.copy, t = this._selectedVehicleId, n = this._journeys ?? [], r = this._syncRunning === !0 || this._journeyActionRunning === !0, i = this._selectedJourneyId !== void 0 && n.some((e) => e.id === this._selectedJourneyId), a = z`
      <div class="trips-head">
        <p>${e.tripsHint}</p>
        ${t ? z`
              <button
                class="ghost-button"
                type="button"
                ?disabled=${r}
                @click=${() => void this._syncVehicle(t)}
              >
                ${e.tripsSync}
              </button>
            ` : H}
      </div>
    `;
		if (!t) return z`
        <div class="trips-panel">
          ${a}
          <p class="trips-status">${e.vehiclesEmpty}</p>
        </div>
      `;
		if ((this._journeysLoading === !0 || this._syncRunning === !0) && n.length === 0) return z`
        <div class="trips-panel">
          ${a}
          <p class="trips-status">
            ${this._syncRunning === !0 ? e.tripsSyncing : e.tripsLoading}
          </p>
        </div>
      `;
		if ((this._journeysError === !0 || this._syncError === !0) && n.length === 0) return z`
        <div class="trips-panel">
          ${a}
          <p class="trips-status trips-error">
            ${this._syncError === !0 ? e.tripsSyncError : e.tripsError}
          </p>
        </div>
      `;
		if (n.length === 0) return z`
        <div class="trips-panel">
          ${a}
          <div class="trips-empty">
            <p>${e.tripsEmpty}</p>
          </div>
        </div>
      `;
		let o = [];
		for (let e of n) {
			let t = this._dayKey(e.start), n = o.find((e) => e.key === t);
			n || (n = {
				key: t,
				label: this._formatDayHeading(e.start),
				journeys: []
			}, o.push(n)), n.journeys.push(e);
		}
		let s = [this._lastSync == null ? e.tripsNeverSynced : e.tripsLastSync(this._formatTimestamp(this._lastSync)), typeof this._journeysTotal == "number" ? e.tripsCount(n.length, this._journeysTotal) : ""].filter((e) => e.length > 0).join(" · ");
		return z`
      <div class="trips-panel">
        ${a}
        ${this._syncRunning === !0 || this._journeysLoading === !0 ? z`
              <p class="trips-status">
                ${this._syncRunning === !0 ? e.tripsSyncing : e.tripsLoading}
              </p>
            ` : z`<p class="trips-status">${s}</p>`}
        ${this._journeysError === !0 ? z`<p class="trips-status trips-error">${e.tripsError}</p>` : H}
        ${this._syncError === !0 ? z`<p class="trips-status trips-error">
              ${e.tripsSyncError}
            </p>` : H}

        <div class="journey-groups">
          ${o.map((t) => z`
              <div class="day-group">
                <h3 class="day-heading">${t.label}</h3>
                <div class="journey-list">
                  ${t.journeys.map((t) => {
			let n = this._selectedJourneyId === t.id, r = t.previous_stop && this._isServiceStop(t.previous_stop) ? t.previous_stop : null;
			return z`
                      <div class="journey-entry">
                        <button
                          class="journey-item ${n ? "selected" : ""}"
                          type="button"
                          aria-expanded=${n ? "true" : "false"}
                          @click=${() => void this._toggleJourneyDetail(t.id)}
                        >
                          <span class="journey-main">
                            <span class="journey-time"
                              >${this._formatTime(t.start)} –
                              ${this._formatTime(t.end)}</span
                            >
                            <span class="journey-meta">
                              <span
                                >${e.tripLegs(t.legs?.length ?? 1)}</span
                              >
                              ${t.merged ? z`<span class="journey-badge"
                                    >${e.tripMergedBadge}</span
                                  >` : H}
                            </span>
                          </span>
                          <span class="journey-metrics">
                            <span class="journey-metric">
                              <span class="journey-metric-label"
                                >${e.tripDistance}</span
                              >
                              <span class="journey-metric-value"
                                >${this._formatDistance(t.distance_m)}</span
                              >
                            </span>
                            <span class="journey-metric">
                              <span class="journey-metric-label"
                                >${e.tripTotalDuration}</span
                              >
                              <span class="journey-metric-value"
                                >${this._formatDuration(t.total_duration_s)}</span
                              >
                            </span>
                            <span class="journey-metric">
                              <span class="journey-metric-label"
                                >${e.tripConsumption}</span
                              >
                              <span class="journey-metric-value"
                                >${this._journeyConsumption(t)}</span
                              >
                            </span>
                          </span>
                        </button>
                        ${n ? this._renderExpandedJourney(t.id) : H}
                      </div>
                      ${r ? z`
                            <div
                              class="day-stop-row ${this._stopKindClass(r)}"
                            >
                              <div class="day-stop-main">
                                <span class="day-stop-kind"
                                  >${this._stopKindLabel(r)}</span
                                >
                                <span
                                  >${this._formatStopRange(r)}</span
                                >
                              </div>
                              <div class="day-stop-values">
                                ${this._stopValues(r).map((e) => z`<span>${e}</span>`)}
                              </div>
                            </div>
                          ` : H}
                    `;
		})}
                </div>
              </div>
            `)}
        </div>

        ${this._selectedJourneyId && !i ? z`
              <div class="journey-entry">
                ${this._renderExpandedJourney(this._selectedJourneyId)}
              </div>
            ` : H}

        ${this._journeysHasMore === !0 ? z`
              <div class="trips-more">
                <button
                  class="ghost-button"
                  type="button"
                  ?disabled=${this._journeysLoadingMore === !0 || this._journeysLoading === !0 || this._journeyActionRunning === !0 || this._syncRunning === !0}
                  @click=${() => void this._loadMoreJourneys()}
                >
                  ${this._journeysLoadingMore === !0 ? e.tripsLoadingMore : e.tripsLoadMore}
                </button>
              </div>
            ` : H}
      </div>
    `;
	}
	render() {
		let e = this.copy, t = this.panel?.config?.version ?? nt, n = this.panel?.config?.repository ?? tt, r = this.hass?.config?.version ?? e.notAvailable, i = this.hass?.user?.name ?? e.notAvailable;
		return z`
      <div class="page">
        <header class="topbar">
          <div class="topbar-start">
            ${this.narrow === !0 ? z`
                  <button
                    class="icon-button"
                    type="button"
                    aria-label=${e.menuLabel}
                    title=${e.menuLabel}
                    @click=${this._handleMenuClick}
                  >
                    ${st}
                  </button>
                ` : H}
            <a
              class="brand"
              href=${n}
              target="_blank"
              rel="noopener noreferrer"
            >
              ${ot}
              <span class="wordmark">Tour<strong>Metry</strong></span>
            </a>
          </div>
          <span class="stage-pill">M2.1</span>
        </header>

        <main>
          <section class="hero">
            <p class="eyebrow">${e.eyebrow}</p>
            <h1>${e.heroTitle}</h1>
            <p class="lead">${e.heroLead}</p>
            <div class="pill-row">
              <span class="status-pill ${this._previewError ? "error" : ""}">
                <span class="status-dot" aria-hidden="true"></span>
                ${this._previewError ? e.statusPillError : e.statusPill}
              </span>
              <span class="chip">Home Assistant</span>
              <span class="chip">M2.1 · ${t}</span>
            </div>
          </section>

          <section class="grid">
            <article class="card">
              <div class="card-heading">
                <span class="card-icon" aria-hidden="true">${ct}</span>
                <h2>${e.builtTitle}</h2>
              </div>
              <ul class="check-list">
                ${e.builtItems.map((e) => z`
                    <li>
                      <span class="check" aria-hidden="true">${ct}</span>
                      <span>${e}</span>
                    </li>
                  `)}
              </ul>
            </article>

            <article class="card">
              <div class="card-heading">
                <span class="card-icon next-icon" aria-hidden="true">
                  ${lt}
                </span>
                <h2>${e.nextTitle}</h2>
              </div>
              <ol class="milestones">
                ${e.milestones.map((e) => z`
                    <li>
                      <span class="milestone-id">${e.id}</span>
                      <div>
                        <h3>${e.title}</h3>
                        <p>${e.text}</p>
                      </div>
                    </li>
                  `)}
              </ol>
            </article>

            <article class="card wide-card">
              <div class="card-heading">
                <span class="card-icon vehicle-icon" aria-hidden="true">
                  ${dt}
                </span>
                <h2>${e.vehiclesTitle}</h2>
              </div>
              ${this._renderVehicles()}
            </article>

            <article class="card wide-card">
              <div class="card-heading">
                <span class="card-icon next-icon" aria-hidden="true">
                  ${lt}
                </span>
                <h2>${e.tripsTitle}</h2>
              </div>
              ${this._renderJourneys()}
            </article>

            <article class="card wide-card">
              <div class="card-heading">
                <span class="card-icon system-icon" aria-hidden="true">
                  ${ut}
                </span>
                <h2>${e.systemTitle}</h2>
              </div>
              <dl class="system-grid">
                <div>
                  <dt>${e.labels.version}</dt>
                  <dd>${t}</dd>
                </div>
                <div>
                  <dt>${e.labels.homeAssistant}</dt>
                  <dd>${r}</dd>
                </div>
                <div>
                  <dt>${e.labels.user}</dt>
                  <dd>${i}</dd>
                </div>
                <div>
                  <dt>${e.labels.language}</dt>
                  <dd>${this.language.toUpperCase()}</dd>
                </div>
              </dl>
            </article>
          </section>
        </main>

        <footer class="footer">
          <p>${e.footer}</p>
          <div class="footer-meta">
            <span>${e.privacyNote}</span>
            <a
              href=${n}
              target="_blank"
              rel="noopener noreferrer"
            >
              ${e.repoLink}
            </a>
          </div>
        </footer>
      </div>
    `;
	}
};
customElements.get("tourmetry-panel") || customElements.define("tourmetry-panel", $);
export { $ as TourmetryPanel };
