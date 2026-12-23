// How the page answers the virtual camera that asks for pictures. Run by tests/test_factory_page.py, or:
// node --test tests/js/camera_picture.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answerPictures } from '../../factory_io/camera/page/camera_picture.js';

/** A virtual camera that gives these answers, one for each request; an Error is a connection that failed. */
function asked(answers) {
  const got = [];
  return {
    got,
    ask: async (picture) => {
      got.push(picture);
      const answer = answers.shift();
      if (answer instanceof Error) throw answer;
      return answer;
    },
  };
}

test('it draws when a picture is wanted and hands it over with the next question', async () => {
  const camera = asked(['draw', 'wait', 'draw', 'none']);
  let drawn = 0;
  await answerPictures({ ask: camera.ask, draw: async () => `picture ${++drawn}`, pause: async () => {} });
  assert.deepEqual(camera.got, [null, 'picture 1', null, 'picture 2']);
});

test('a page that nobody asks for pictures draws none and asks once', async () => {
  const camera = asked(['none']);
  await answerPictures({ ask: camera.ask, draw: () => assert.fail('drew'), pause: async () => {} });
  assert.equal(camera.got.length, 1);
});

test('a page that was replaced stops and says so', async () => {
  const camera = asked(['draw', 'replaced']);
  assert.equal(await answerPictures({ ask: camera.ask, draw: async () => 'picture', pause: async () => {} }), 'replaced');
});

test('when the virtual camera is started again, the page goes on', async () => {
  const camera = asked(['draw', new Error('no connection'), new Error('no connection'), 'draw', 'none']);
  let pauses = 0;
  await answerPictures({ ask: camera.ask, draw: async () => 'picture', pause: async () => { pauses++; } });
  assert.equal(pauses, 2);
  // The picture that could not be sent is old by then.
  assert.deepEqual(camera.got, [null, 'picture', null, null, 'picture']);
});
