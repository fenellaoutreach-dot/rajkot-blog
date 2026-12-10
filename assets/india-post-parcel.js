const parcelForm = document.querySelector('#parcel-tool');
const parcelResult = document.querySelector('#parcel-result');
const parcelPrices = document.querySelector('#parcel-prices');
const tariff = [
  [500, 28, 65, 70, 72], [1000, 48, 91, 106, 114],
  [1500, 60, 117, 142, 171], [2000, 87, 160, 198, 239],
  [3000, 116, 219, 277, 337], [4000, 145, 268, 344, 420],
  [5000, 174, 324, 420, 515]
];
function calculateParcel() {
  parcelPrices.replaceChildren();
  if (!parcelForm.checkValidity()) {
    parcelResult.textContent = 'Enter all four positive measurements.';
    return;
  }
  const dimensions = ['length', 'width', 'height'].map(name =>
    Math.round(parcelForm.elements[name].valueAsNumber * 10)
  ).sort((a, b) => b - a);
  const [long, middle, short] = dimensions;
  const grams = parcelForm.elements.grams.valueAsNumber;
  const volumeGrams = long * middle * short / 5000;
  const billed = Math.max(grams, volumeGrams);
  if (long > 1500 || long + 2 * (middle + short) > 3000 || billed > 35000 ||
      (grams <= 500 && (long < 138 || middle < 88))) {
    parcelResult.textContent = 'Outside the size or weight range covered here. Confirm booking eligibility with India Post.';
    return;
  }
  const format = g => (g / 1000).toLocaleString('en-IN', {maximumFractionDigits: 6});
  parcelResult.textContent = 'Volumetric weight ' + format(volumeGrams) + ' kg · Packed weight ' + format(grams) + ' kg · Chargeable weight ' + format(billed) + ' kg. Base postage before GST and extras:';
  const row = tariff.find(slab => billed <= slab[0]) || tariff[tariff.length - 1];
  const extra = Math.max(0, Math.ceil((billed - 5000) / 1000));
  ['Local', 'Within state', 'Zone / metro', 'Other states'].forEach((zone, i) => {
    const label = document.createElement('dt');
    const price = document.createElement('dd');
    label.textContent = zone;
    price.textContent = '₹' + (row[i + 1] + extra * [30, 50, 70, 90][i]);
    parcelPrices.append(label, price);
  });
}
parcelForm.addEventListener('submit', event => {
  event.preventDefault();
  calculateParcel();
});
parcelForm.addEventListener('input', calculateParcel);
calculateParcel();
