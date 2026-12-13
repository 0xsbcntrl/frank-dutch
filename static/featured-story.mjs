export function pickStory(stories, previous, random = Math.random) {
  const eligible = stories.length > 1 ? stories.filter(story => story !== previous) : stories;
  return eligible[Math.floor(random() * eligible.length)];
}

const card = globalThis.document?.querySelector('[data-home-story]');
if (card) {
  const storageKey = card.dataset.studyLanguage === 'ko' ? 'frank-korean.featured-story' : 'frank-dutch.featured-story';
  const choices = new Map([...document.querySelectorAll('template[data-home-story-choice]')]
    .map(template => [template.dataset.homeStoryChoice, template]));
  let previous;
  try {
    previous = sessionStorage.getItem(storageKey);
  } catch {
    // The random selection still works when browser storage is unavailable.
  }
  const slug = pickStory([...choices.keys()], previous);
  if (slug) {
    if (slug !== card.dataset.featuredSlug) {
      card.replaceChildren(choices.get(slug).content.cloneNode(true));
      card.dataset.featuredSlug = slug;
    }
    try {
      sessionStorage.setItem(storageKey, slug);
    } catch {
      // The card is already visible.
    }
  }
}
