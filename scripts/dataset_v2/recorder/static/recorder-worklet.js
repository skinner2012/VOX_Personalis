// AudioWorklet processor of the Dataset v2 recorder (S3-M1 T5).
//
// It runs on the audio thread and does one thing: hand every block of the microphone's samples
// (128 frames at the context's rate) to the page, unprocessed. The page decides which blocks
// belong to a take, so this processor never needs to know about Record or Stop.
class CaptureProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (channel) {
      // The engine reuses its buffer for the next block, so copy it and transfer the copy.
      const block = channel.slice();
      this.port.postMessage(block, [block.buffer]);
    }
    // No input means no block is sent, which the take check sees as a gap, not as silence.
    return true; // keep running for the whole session
  }
}

registerProcessor("capture-processor", CaptureProcessor);
