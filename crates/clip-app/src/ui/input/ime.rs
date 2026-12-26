use super::*;
#[cfg(windows)]
use clip_platform::PopupWindow;

#[cfg(windows)]
pub(super) struct PasswordIme {
    guard: Option<<crate::Popup as PopupWindow>::ImeGuard>,
    _focus: Subscription,
    _activation: Subscription,
}

impl Field {
    /// Masked privacy-rule samples may use an IME. Vault passphrases never accept preedit.
    pub fn password(mut self, window: &mut Window, cx: &mut Context<Self>) -> Self {
        self.doc.masked = true;
        self.password = true;
        #[cfg(windows)]
        {
            self.ime = Some(Box::new(PasswordIme {
                guard: None,
                _focus: cx.on_focus(&self.focus, window, |this, w, _| this.sync_ime(w)),
                _activation: cx.observe_window_activation(window, |this, w, _| this.sync_ime(w)),
            }));
        }
        self.focus(window, cx);
        #[cfg(windows)]
        self.sync_ime(window);
        self
    }

    #[cfg(windows)]
    fn sync_ime(&mut self, w: &mut Window) {
        if let Some(ime) = &mut self.ime {
            if !self.focus.is_focused(w) || !w.is_window_active() {
                ime.guard = None;
            } else if ime.guard.is_none() {
                ime.guard = crate::native_popup(w)
                    .ok()
                    .and_then(|popup| popup.suspend_ime());
            }
        }
    }

    pub(super) fn resume_ime(&mut self) {
        #[cfg(windows)]
        if let Some(ime) = &mut self.ime {
            ime.guard = None;
        }
    }
}

impl EntityInputHandler for Field {
    fn text_for_range(
        &mut self,
        r: Range<usize>,
        adjusted: &mut Option<Range<usize>>,
        _: &mut Window,
        _: &mut Context<Self>,
    ) -> Option<String> {
        let span = bytes(self.text(), r);
        let actual = units(self.text(), span.clone());
        *adjusted = Some(actual.clone());
        Some(if self.doc.masked {
            "•".repeat(actual.len())
        } else {
            self.text()[span].to_owned()
        })
    }

    fn selected_text_range(
        &mut self,
        ignore_disabled: bool,
        _: &mut Window,
        _: &mut Context<Self>,
    ) -> Option<UTF16Selection> {
        let c = self.doc.cursor;
        (!self.options.disabled || ignore_disabled).then(|| UTF16Selection {
            range: units(self.text(), c.range()),
            reversed: c.head < c.anchor,
        })
    }
    fn set_selected_text_range(&mut self, r: Range<usize>, w: &mut Window, cx: &mut Context<Self>) {
        self.doc.cursor = Cursor::select(bytes(self.text(), r));
        self.selection_changed(w, cx);
    }
    fn text_length_utf16(&mut self, _: &mut Window, _: &mut Context<Self>) -> Option<usize> {
        Some(self.text().encode_utf16().count())
    }
    fn accepts_text_input(&self, _: &mut Window, _: &mut Context<Self>) -> bool {
        !self.password && !self.options.disabled
    }
    fn marked_text_range(&self, _: &mut Window, _: &mut Context<Self>) -> Option<Range<usize>> {
        self.doc.marked.clone().map(|r| units(self.text(), r))
    }
    fn unmark_text(&mut self, _: &mut Window, cx: &mut Context<Self>) {
        self.doc.marked = None;
        cx.notify();
    }
    fn paste(&mut self, item: ClipboardItem, w: &mut Window, cx: &mut Context<Self>) {
        if let Some(value) = item.text() {
            self.replace(None, &Zeroizing::new(value), false, None, w, cx);
        }
    }
    fn replace_text_in_range(
        &mut self,
        r: Option<Range<usize>>,
        text: &str,
        w: &mut Window,
        cx: &mut Context<Self>,
    ) {
        self.replace(r.map(|r| bytes(self.text(), r)), text, false, None, w, cx);
    }
    fn replace_and_mark_text_in_range(
        &mut self,
        r: Option<Range<usize>>,
        text: &str,
        selected: Option<Range<usize>>,
        w: &mut Window,
        cx: &mut Context<Self>,
    ) {
        if self.password {
            return;
        }
        let range = r.map(|r| bytes(self.text(), r));
        self.replace(range, text, true, selected, w, cx);
    }
    fn bounds_for_range(
        &mut self,
        r: Range<usize>,
        bounds: Bounds<Pixels>,
        _: &mut Window,
        _: &mut Context<Self>,
    ) -> Option<Bounds<Pixels>> {
        let span = bytes(self.text(), r);
        Some(
            self.view
                .lines
                .iter()
                .find(|l| l.start <= span.start && l.end >= span.start)
                .map_or(bounds, |l| l.bounds(&self.doc, span, self.view.height)),
        )
    }
    fn selection_bounds_for_range(
        &mut self,
        r: Range<usize>,
        _: Bounds<Pixels>,
        _: &mut Window,
        _: &mut Context<Self>,
    ) -> Vec<Bounds<Pixels>> {
        let span = bytes(self.text(), r);
        self.view
            .lines
            .iter()
            .filter(|l| span.start <= l.end && span.end >= l.start)
            .map(|l| l.bounds(&self.doc, span.clone(), self.view.height))
            .collect()
    }
    fn character_index_for_point(
        &mut self,
        p: Point<Pixels>,
        _: &mut Window,
        _: &mut Context<Self>,
    ) -> Option<usize> {
        let i = self.view.hit(&self.doc, p)?;
        Some(self.text()[..i].encode_utf16().count())
    }
}
