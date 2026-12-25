// Run in a TikTok search page. Keeps only public video fields from the search responses the page receives,
// for every keyword searched until the page is reloaded.
window.tt ||= (() => {
  const found = {}, state = { keyword: null, more: null, errors: [] }, original = window.fetch;
  const add = (v) => {
    const items = found[state.keyword];
    if (!v?.id || !v.author || items["v" + v.id]) return;
    const s = { ...v.stats, ...v.statsV2 }, name = v.author.uniqueId;
    items["v" + v.id] = {
      title: v.desc, author: name, published: v.createTime, duration: v.video?.duration,
      link: `https://www.tiktok.com/@${name}/${v.imagePost ? "photo" : "video"}/${v.id}`,
      views: s.playCount, likes: s.diggCount, comments: s.commentCount, shares: s.shareCount, saves: s.collectCount,
      music: v.music?.title?.includes(v.music.authorName) ? v.music.title : [v.music?.title, v.music?.authorName].filter(Boolean).join(" - "),
      hashtags: v.challenges?.map((c) => c.title), seen: Date.now() / 1000,
    };
  };
  window.fetch = async function (...args) {
    const response = await original.apply(this, args);
    try {
      const url = new URL(args[0]?.url || args[0], location.href);
      if (url.pathname === "/api/search/item/full/") {
        response.clone().json().then((j) => {
          if (j.status_code) state.errors.push(j.status_code);
          state.keyword = url.searchParams.get("keyword");
          found[state.keyword] ||= {};
          state.more = !!j.has_more;
          (j.item_list || []).forEach(add);
        }).catch(() => state.errors.push("unreadable response"));
      }
    } catch {}
    return response;
  };
  return {
    status: () => JSON.stringify({ ...state, videos: Object.entries(found).map(([k, v]) => [k, Object.keys(v).length]) }),
    save: () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(Object.fromEntries(Object.entries(found).map(([k, v]) => [k, Object.values(v)])))]));
      a.download = `tiktok-search-${Date.now()}.json`;
      a.click();
      return a.download;
    },
  };
})();
tt.status();
