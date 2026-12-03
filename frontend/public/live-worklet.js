// Forwards microphone samples of the first channel to the main thread, which resamples and frames them.
class LiveCaptureProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (channel && channel.length > 0) this.port.postMessage(channel.slice(0));
    return true;
  }
}

registerProcessor("live-capture", LiveCaptureProcessor);
