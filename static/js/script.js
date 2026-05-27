// File: static/js/script.js (Versi Final dengan Label K-Means)

let currentRecommendation = null;
let newSuggestion = null;

function getOrCreateUserId() {
    let userId = localStorage.getItem('sigizi_user_id');
    if (!userId) {
        userId = 'user_' + Date.now() + Math.random().toString(36).substring(2, 9);
        localStorage.setItem('sigizi_user_id', userId);
    }
    return userId;
}

document.addEventListener('DOMContentLoaded', function() {
    getOrCreateUserId();
    const form = document.getElementById('user-form');
    const resultContainer = document.getElementById('result-container');
    const resultContent = document.getElementById('result-content');
    const loadingIndicator = document.getElementById('loading');
    const rerollBtn = document.getElementById('reroll-btn');
    const modal = document.getElementById('suggestion-modal');
    const suggestionPreview = document.getElementById('suggestion-preview');
    const confirmChangeBtn = document.getElementById('confirm-change-btn');
    const cancelChangeBtn = document.getElementById('cancel-change-btn');

    async function getRecommendation(isReroll = false) {
        if (!form.checkValidity()) {
            form.reportValidity();
            return;
        }
        const formData = {
            umur: form.elements.umur.value,
            jenis_kelamin: form.elements.jenis_kelamin.value,
            tinggi: form.elements.tinggi.value,
            berat: form.elements.berat.value,
            aktivitas: form.elements.aktivitas.value,
            tujuan: form.elements.tujuan.value,
        };

        loadingIndicator.classList.remove('hidden');
        if (!isReroll) {
            resultContent.innerHTML = '';
            rerollBtn.classList.add('hidden');
            resultContainer.classList.remove('hidden');
        }

        try {
            const userId = getOrCreateUserId();
            const response = await fetch('/recommend', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ...formData, user_id: userId, reroll: isReroll }),
            });
            loadingIndicator.classList.add('hidden');
            const result = await response.json();
            if (!response.ok) { throw new Error(result.error || 'Terjadi kesalahan.'); }
            
            if (isReroll) {
                newSuggestion = result;
                displaySuggestionPreview(newSuggestion);
                modal.classList.remove('hidden');
            } else {
                currentRecommendation = result;
                displayResults(currentRecommendation);
                rerollBtn.classList.remove('hidden');
            }
        } catch (error) {
            resultContent.innerHTML = `<p style="color: red; text-align: center;"><b>Error:</b> ${error.message}</p>`;
            loadingIndicator.classList.add('hidden');
        }
    }

    form.addEventListener('submit', function(event) {
        event.preventDefault();
        getRecommendation(false);
    });
    rerollBtn.addEventListener('click', function() { getRecommendation(true); });

    confirmChangeBtn.addEventListener('click', () => {
        if (newSuggestion && newSuggestion.rekomendasi_menu) {
            for (const porsi in newSuggestion.rekomendasi_menu) {
                newSuggestion.rekomendasi_menu[porsi].items.forEach(item => {
                    sendRating(item['Nama Makanan'], 1);
                });
            }
        }
        currentRecommendation = newSuggestion;
        displayResults(currentRecommendation);
        modal.classList.add('hidden');
    });
    cancelChangeBtn.addEventListener('click', () => { modal.classList.add('hidden'); });

    function displayResults(data) {
        const html = buildMenuHTML(data, false);
        resultContent.innerHTML = html;
    }
    function displaySuggestionPreview(data) {
        const html = buildMenuHTML(data, true);
        suggestionPreview.innerHTML = html;
    }

    function buildMenuHTML(data, isPreview) {
        const { kebutuhan_harian, rekomendasi_menu } = data;
        let html = ``;
        if (!isPreview) {
            html += `<h2>Rencana Gizi Personal Anda</h2><h3>Target Harian</h3><div class="nutrition-summary"><div>Kalori<span>${kebutuhan_harian.kalori}</span>kcal</div><div>Protein<span>${kebutuhan_harian.protein_g}</span>g</div><div>Karbohidrat<span>${kebutuhan_harian.karbohidrat_g}</span>g</div><div>Lemak<span>${kebutuhan_harian.lemak_g}</span>g</div></div>`;
        }
        let totalKaloriRekomendasi = 0;
        for (const porsi in rekomendasi_menu) {
            const detailPorsi = rekomendasi_menu[porsi];
            totalKaloriRekomendasi += detailPorsi.total_kalori_porsi;
            if (detailPorsi.items.length === 0) continue;

            html += `<h3>${porsi.replace('_', ' ').charAt(0).toUpperCase() + porsi.slice(1).replace('_', ' ')} (~${detailPorsi.total_kalori_porsi} kkal)</h3><table><thead><tr><th>Nama Makanan</th><th>Porsi Rekomendasi</th><th>Kalori Porsi</th></tr></thead><tbody>`;
            
            detailPorsi.items.forEach(item => {
                const kaloriPorsi = Math.round((item['Kalori (kcal/100g)'] / 100) * item['Gram_Rekomendasi']);
                const foodNameClean = item['Nama Makanan'].replace(/'/g, "\\'");
                
                // --- PERUBAHAN KUNCI DI SINI: Tambahkan Label Cluster ---
                // Cek apakah 'ClusterLabel' ada di data, jika tidak, tampilkan string kosong
                const clusterLabel = item['ClusterLabel'] ? `<span class="cluster-label">(${item['ClusterLabel']})</span>` : '';
                
                html += `
                    <tr>
                        <td>
                            ${item['Nama Makanan']}
                            <br>
                            ${clusterLabel}
                        </td>
                        <td><strong>${item['Gram_Rekomendasi']} gram</strong></td>
                        <td>${kaloriPorsi} kkal</td>
                `;
                // --- AKHIR PERUBAHAN ---

                // if (!isPreview) {
                //     html += `<td class="rating-buttons"><button onclick="rateFood(event, '${foodNameClean}', 1)">👍</button><button onclick="rateFood(event, '${foodNameClean}', -1)">👎</button></td>`;
                // }
                html += `</tr>`;
            });
            html += `</tbody></table>`;
        }
        html += `<h3 style="text-align:center; margin-top: 20px;">Total Kalori Rencana Menu: ${totalKaloriRekomendasi} kkal</h3>`;
        return html;
    }
});

function sendRating(namaMakanan, rating) {
    const userId = getOrCreateUserId();
    fetch('/rate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, nama_makanan: namaMakanan, rating: rating }),
    })
    .then(r => r.json()).then(d => console.log('Rating terkirim:', d.message))
    .catch(e => console.error('Error:', e));
}

function rateFood(event, namaMakanan, rating) {
    sendRating(namaMakanan, rating);
    const btn = event.target;
    const container = btn.parentElement;
    if (rating === 1) { btn.classList.add('rated-like'); } 
    else { btn.classList.add('rated-dislike'); }
    container.querySelectorAll('button').forEach(b => { b.disabled = true; });
}
window.rateFood = rateFood;