import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pickStory } from '../static/featured-story.mjs';

test('picks from the pool without repeating the previous feature', () => {
  const stories = ['persimmon', 'porridge', 'jumong'];
  assert.equal(pickStory(stories, 'porridge', () => 0), 'persimmon');
  assert.equal(pickStory(stories, 'porridge', () => 0.99), 'jumong');
  assert.equal(pickStory(stories, 'removed', () => 0.5), 'porridge');
});

test('keeps the only story available and accepts an empty pool', () => {
  assert.equal(pickStory(['jumong'], 'jumong', () => 0.5), 'jumong');
  assert.equal(pickStory([], undefined, () => 0.5), undefined);
});
